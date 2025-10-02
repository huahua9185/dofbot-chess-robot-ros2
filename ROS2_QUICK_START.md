# ROS 2 Humble 快速开始指南

## 🎉 项目现状

已成功迁移到 ROS 2 Humble！

### ✅ 已完成的包

1. **chess_msgs** - 消息/服务/动作定义
   - 4个消息类型 (BoardState, ChessMove, GameStatus, PiecePosition)
   - 4个服务类型 (CalculateMove, CalibrateBoard, GetBoardState, MoveToPosition)
   - 2个动作类型 (ExecuteMove, PickAndPlace)

2. **chess_common** - 通用工具
   - CoordinateTransformer - 坐标转换器
   - 测试节点验证功能

### 🔧 环境信息

- **操作系统**: Ubuntu 22.04 LTS
- **ROS版本**: ROS 2 Humble
- **Python**: 3.10
- **构建系统**: colcon

---

## 📦 安装和构建

### 1. 构建工作空间

```bash
cd ~/chess/chess_robot_ros2_ws

# 加载ROS 2环境
source /opt/ros/humble/setup.bash

# 构建所有包
colcon build

# 或者只构建特定包
colcon build --packages-select chess_msgs chess_common
```

### 2. 加载环境变量

```bash
# 加载工作空间
source ~/chess/chess_robot_ros2_ws/install/setup.bash

# 添加到bashrc (可选,方便下次使用)
echo "source ~/chess/chess_robot_ros2_ws/install/setup.bash" >> ~/.bashrc
```

---

## 🚀 运行测试

### 测试节点

运行测试节点验证ROS 2功能：

```bash
cd ~/chess/chess_robot_ros2_ws
source install/setup.bash

# 运行测试节点
ros2 run chess_common test_node
```

**预期输出**:
```
[INFO] [chess_test_node]: Chess Test Node started
[INFO] [chess_test_node]: 坐标转换测试: e4 -> (20.0, -20.0, 0.0) mm
[INFO] [chess_test_node]: 发布走法: e2e4
[INFO] [chess_test_node]: 发布棋盘状态 (回合 #1)
...
```

### 监控话题

在另一个终端查看发布的消息：

```bash
# 查看所有话题
ros2 topic list

# 监听走法消息
ros2 topic echo /chess/test_move

# 监听棋盘状态
ros2 topic echo /chess/test_board
```

### 查看节点信息

```bash
# 查看所有节点
ros2 node list

# 查看节点详情
ros2 node info /chess_test_node
```

---

## 🛠️ ROS 2 常用命令

### 包管理

```bash
# 列出所有包
ros2 pkg list

# 查找包
ros2 pkg prefix chess_msgs

# 列出可执行文件
ros2 pkg executables chess_common
```

### 话题操作

```bash
# 列出所有话题
ros2 topic list

# 查看话题类型
ros2 topic info /chess/test_move

# 查看消息定义
ros2 interface show chess_msgs/msg/ChessMove

# 发布消息
ros2 topic pub /chess/test_move chess_msgs/msg/ChessMove \
  "{from_square: 'e2', to_square: 'e4', uci: 'e2e4'}"
```

### 服务操作

```bash
# 列出所有服务
ros2 service list

# 查看服务类型
ros2 service type /service_name

# 调用服务
ros2 service call /service_name chess_msgs/srv/GetBoardState
```

### 查看消息定义

```bash
# 查看消息
ros2 interface show chess_msgs/msg/BoardState

# 查看服务
ros2 interface show chess_msgs/srv/CalculateMove

# 查看动作
ros2 interface show chess_msgs/action/ExecuteMove
```

---

## 📝 开发指南

### 创建新的ROS 2节点

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from chess_msgs.msg import ChessMove
from std_msgs.msg import Header

class MyChessNode(Node):
    def __init__(self):
        super().__init__('my_chess_node')

        # 创建发布者
        self.publisher = self.create_publisher(
            ChessMove,
            '/chess/my_topic',
            10
        )

        # 创建订阅者
        self.subscription = self.create_subscription(
            ChessMove,
            '/chess/test_move',
            self.move_callback,
            10
        )

        # 创建定时器
        self.timer = self.create_timer(1.0, self.timer_callback)

        self.get_logger().info('Node started')

    def timer_callback(self):
        msg = ChessMove()
        msg.header = Header()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.from_square = 'e2'
        msg.to_square = 'e4'

        self.publisher.publish(msg)
        self.get_logger().info('Published move')

    def move_callback(self, msg):
        self.get_logger().info(f'Received move: {msg.uci}')


def main(args=None):
    rclpy.init(args=args)
    node = MyChessNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
```

### 使用CoordinateTransformer

```python
from chess_common import CoordinateTransformer

class MyNode(Node):
    def __init__(self):
        super().__init__('my_node')

        # 创建坐标转换器 (传入node对象以使用TF功能)
        self.transformer = CoordinateTransformer(node=self)

    def example_usage(self):
        # 棋盘格子 -> 世界坐标
        world_pos = self.transformer.chess_square_to_world('e4')
        self.get_logger().info(f'e4 position: {world_pos}')

        # 世界坐标 -> 棋盘格子
        square = self.transformer.world_to_chess_square((20.0, -20.0, 0.0))
        self.get_logger().info(f'Position (20, -20, 0) is square: {square}')

        # 获取墓地位置
        cemetery_pos = self.transformer.get_cemetery_position('P', index=0)
        self.get_logger().info(f'Cemetery position: {cemetery_pos}')
```

---

## 🔄 ROS 1 vs ROS 2 主要差异

| 功能 | ROS 1 | ROS 2 |
|------|-------|-------|
| 客户端库 | rospy | rclpy |
| 节点初始化 | `rospy.init_node()` | `Node()` 类 |
| 发布者 | `rospy.Publisher()` | `create_publisher()` |
| 订阅者 | `rospy.Subscriber()` | `create_subscription()` |
| 日志 | `rospy.loginfo()` | `node.get_logger().info()` |
| 频率控制 | `rospy.Rate()` | `create_timer()` |
| 构建系统 | catkin_make | colcon build |
| Launch文件 | XML | Python |
| 时间戳 | `rospy.Time.now()` | `node.get_clock().now()` |

---

## 🐛 常见问题

### Q1: colcon build失败

```bash
# 清除构建缓存
cd ~/chess/chess_robot_ros2_ws
rm -rf build install log

# 重新构建
source /opt/ros/humble/setup.bash
colcon build
```

### Q2: 找不到消息类型

```bash
# 确保已source工作空间
source ~/chess/chess_robot_ros2_ws/install/setup.bash

# 验证消息是否可用
ros2 interface list | grep chess_msgs
```

### Q3: 节点无法启动

```bash
# 检查节点是否已注册
ros2 pkg executables chess_common

# 查看详细错误
ros2 run chess_common test_node --ros-args --log-level debug
```

### Q4: Python导入错误

```bash
# 确保Python路径正确
echo $PYTHONPATH

# 重新构建包
colcon build --packages-select chess_common --force-cmake-configure
```

---

## 📊 当前状态总结

### ✅ 已实现

- [x] ROS 2 Humble 工作空间
- [x] chess_msgs 包 (10个消息/服务/动作定义)
- [x] chess_common 包 (坐标转换工具)
- [x] 测试节点验证功能
- [x] 构建系统配置

### 🚧 待实现 (需要继续迁移)

- [ ] chess_vision 包 (视觉识别)
- [ ] chess_control 包 (机械臂控制)
- [ ] chess_engine 包 (AI引擎)
- [ ] chess_coordinator 包 (游戏管理)
- [ ] Python launch文件
- [ ] 完整的仿真验证

---

## 🎯 下一步计划

1. **继续迁移核心包**
   - 迁移chess_vision到ROS 2
   - 迁移chess_control到ROS 2
   - 迁移chess_engine到ROS 2
   - 迁移chess_coordinator到ROS 2

2. **创建Launch文件**
   - 将ROS 1 XML launch转换为ROS 2 Python launch
   - 创建完整系统启动文件

3. **测试和验证**
   - 单元测试
   - 集成测试
   - 仿真测试

---

## 📚 参考资源

- [ROS 2 Humble文档](https://docs.ros.org/en/humble/)
- [ROS 1到ROS 2迁移指南](https://docs.ros.org/en/humble/How-To-Guides/Migrating-from-ROS1.html)
- [colcon构建工具](https://colcon.readthedocs.io/)
- [rclpy API文档](https://docs.ros.org/en/humble/p/rclpy/)

---

**更新日期**: 2025-10-02
**版本**: 0.1 (初始ROS 2迁移)
