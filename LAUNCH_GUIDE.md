# ROS 2 Launch 文件使用指南

## 概述

本项目提供了多个 Python launch 文件，用于启动完整系统或单独测试各个模块。

## 环境准备

```bash
cd ~/chess/chess_robot_ros2_ws
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
```

## Launch 文件列表

### 1. 完整系统启动

#### 主系统启动文件
```bash
# 启动完整系统（默认实物模式）
ros2 launch chess_coordinator chess_robot.launch.py

# 仿真模式启动
ros2 launch chess_coordinator chess_robot.launch.py sim:=true

# 自定义难度和检测方法
ros2 launch chess_coordinator chess_robot.launch.py \
  sim:=false \
  difficulty:=hard \
  detection_method:=edge
```

**参数说明：**
- `sim`: 仿真模式开关 (true/false)
- `difficulty`: AI难度 (beginner/easy/medium/hard/expert)
- `detection_method`: 棋盘检测方法 (aruco/edge)

---

### 2. 视觉识别模块

#### 2.1 单独启动摄像头
```bash
# 默认参数
ros2 launch chess_vision camera.launch.py

# 自定义摄像头设备和帧率
ros2 launch chess_vision camera.launch.py \
  camera_device:=0 \
  frame_rate:=30
```

**参数说明：**
- `camera_device`: 摄像头设备ID (0对应/dev/video0)
- `frame_rate`: 帧率 (FPS)

#### 2.2 完整视觉系统
```bash
# 默认使用ArUco检测和传统分类方法
ros2 launch chess_vision vision.launch.py

# 使用边缘检测和TFLite分类
ros2 launch chess_vision vision.launch.py \
  detection_method:=edge \
  classification_method:=tflite \
  debug:=true
```

**参数说明：**
- `detection_method`: 棋盘检测方法 (aruco/edge)
- `classification_method`: 棋子分类方法 (tflite/traditional)
- `debug`: 启用调试可视化 (true/false)

---

### 3. AI引擎模块

```bash
# 默认中等难度
ros2 launch chess_engine stockfish.launch.py

# 自定义难度和引擎路径
ros2 launch chess_engine stockfish.launch.py \
  difficulty:=expert \
  engine_path:=/usr/games/stockfish \
  skill_level:=20 \
  time_limit:=5.0
```

**参数说明：**
- `difficulty`: AI难度预设 (beginner/easy/medium/hard/expert)
- `engine_path`: Stockfish可执行文件路径
- `skill_level`: Stockfish技能等级 (0-20)
- `time_limit`: 计算时间限制（秒）

---

### 4. 机械臂控制模块

#### 4.1 单独启动驱动
```bash
# 实物模式
ros2 launch chess_control dofbot_driver.launch.py

# 仿真模式
ros2 launch chess_control dofbot_driver.launch.py sim:=true

# 自定义串口
ros2 launch chess_control dofbot_driver.launch.py \
  sim:=false \
  serial_port:=/dev/ttyUSB0
```

**参数说明：**
- `sim`: 仿真模式 (true/false)
- `serial_port`: DOFBOT串口设备路径

#### 4.2 完整机械臂控制
```bash
# 启动驱动+控制器
ros2 launch chess_control arm_control.launch.py

# 仿真模式
ros2 launch chess_control arm_control.launch.py sim:=true
```

---

### 5. 游戏协调模块

```bash
# 默认人类执白，手动开始
ros2 launch chess_coordinator game_manager.launch.py

# 人类执黑，自动开始
ros2 launch chess_coordinator game_manager.launch.py \
  human_color:=black \
  auto_start:=true
```

**参数说明：**
- `human_color`: 人类玩家颜色 (white/black)
- `auto_start`: 启动后自动开始游戏 (true/false)

---

### 6. 工具和测试

#### 坐标转换测试
```bash
ros2 launch chess_common coordinate_test.launch.py
```

---

## 常用启动组合

### 场景1：测试摄像头
```bash
# 终端1：启动摄像头
ros2 launch chess_vision camera.launch.py

# 终端2：查看图像话题
ros2 run rqt_image_view rqt_image_view
```

### 场景2：测试视觉识别
```bash
# 终端1：启动完整视觉系统（开启调试）
ros2 launch chess_vision vision.launch.py debug:=true

# 终端2：查看棋盘状态
ros2 topic echo /chess_vision/board_state
```

### 场景3：测试AI引擎
```bash
# 终端1：启动Stockfish
ros2 launch chess_engine stockfish.launch.py difficulty:=medium

# 终端2：发送服务请求
ros2 service call /chess_engine/calculate_move chess_msgs/srv/CalculateMove \
  "{fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'}"
```

### 场景4：测试机械臂（仿真）
```bash
# 终端1：启动仿真机械臂
ros2 launch chess_control arm_control.launch.py sim:=true

# 终端2：查看关节状态
ros2 topic echo /chess_control/joint_states
```

### 场景5：完整系统仿真
```bash
ros2 launch chess_coordinator chess_robot.launch.py \
  sim:=true \
  difficulty:=medium \
  detection_method:=aruco
```

---

## 监控和调试工具

### 查看节点
```bash
ros2 node list
```

### 查看话题
```bash
ros2 topic list
ros2 topic echo /chess_vision/board_state
ros2 topic hz /camera/image_raw
```

### 查看服务
```bash
ros2 service list
ros2 service type /chess_engine/calculate_move
```

### 图形化工具
```bash
# 节点关系图
rqt_graph

# 图像查看
rqt_image_view

# 控制台日志
rqt_console
```

---

## 故障排查

### 摄像头无法打开
```bash
# 检查设备
ls -l /dev/video*

# 测试权限
v4l2-ctl --list-devices

# 添加用户到video组
sudo usermod -a -G video $USER
```

### 机械臂无法连接
```bash
# 检查串口
ls -l /dev/ttyUSB*

# 测试权限
sudo usermod -a -G dialout $USER

# 重新登录生效
```

### Stockfish未找到
```bash
# 安装Stockfish
sudo apt install stockfish

# 验证路径
which stockfish
```

### 包未找到
```bash
# 重新构建
cd ~/chess/chess_robot_ros2_ws
colcon build --symlink-install

# 重新source
source install/setup.bash
```

---

## 开发建议

1. **模块化测试**：先单独测试各个模块，确保正常后再启动完整系统
2. **仿真优先**：实物测试前先在仿真环境验证
3. **日志记录**：使用 `ros2 bag record` 记录关键话题用于离线分析
4. **参数调试**：通过launch参数灵活调整系统行为

---

## 相关文档

- [ROS2_QUICK_START.md](ROS2_QUICK_START.md) - ROS 2快速开始指南
- [MIGRATION_SUMMARY.md](MIGRATION_SUMMARY.md) - 迁移总结报告
- [../CLAUDE.md](../CLAUDE.md) - 项目总体指南
