# DOFBOT Chess Robot - ROS2

🤖 基于DOFBOT-Pro机械臂和Jetson Orin Nano的智能国际象棋对弈系统

[![ROS2](https://img.shields.io/badge/ROS2-Humble-blue)](https://docs.ros.org/en/humble/)
[![Python](https://img.shields.io/badge/Python-3.10-green)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 🎯 项目简介

这是一个完整的智能国际象棋对弈机器人系统，集成了计算机视觉、AI引擎和机械臂控制。系统基于ROS2 Humble开发，可以自主识别棋盘、计算走法并执行机械臂移动。

### ✨ 核心功能

- 🎥 **视觉识别**: 基于OpenCV的棋盘检测和棋子分类
- 🧠 **AI引擎**: 集成Stockfish引擎，支持5个难度级别
- 🦾 **机械臂控制**: DOFBOT-Pro 6自由度机械臂精准控制
- 🎮 **游戏管理**: 完整的对弈流程管理和状态机
- 📊 **坐标转换**: 精确的手眼标定和坐标系统

## 🚀 快速开始

### 环境要求

- Ubuntu 22.04
- ROS2 Humble
- Python 3.10+
- OpenCV 4.x
- DOFBOT-Pro机械臂

### 安装

```bash
# 克隆仓库
git clone https://github.com/YOUR_USERNAME/dofbot-chess-robot-ros2.git
cd dofbot-chess-robot-ros2

# 安装依赖
sudo apt update
sudo apt install ros-humble-desktop python3-opencv python3-numpy

# 编译
colcon build

# Source环境
source install/setup.bash
```

### 运行

```bash
# 启动完整系统
ros2 launch chess_coordinator chess_robot.launch.py

# 仿真模式
ros2 launch chess_coordinator chess_robot.launch.py sim:=true

# 自定义参数
ros2 launch chess_coordinator chess_robot.launch.py \
    difficulty:=hard \
    camera_device:=0 \
    detection_method:=aruco
```

## 📦 系统架构

```
chess_robot_ros2_ws/
├── src/
│   ├── chess_msgs/         # 消息/服务/动作定义
│   ├── chess_common/       # 通用工具和坐标转换
│   ├── chess_vision/       # 视觉识别系统
│   ├── chess_control/      # 机械臂控制
│   ├── chess_engine/       # AI引擎
│   └── chess_coordinator/  # 游戏协调器
```

### ROS2节点

| 节点 | 功能 |
|------|------|
| camera_node | 摄像头图像采集 |
| board_detector_node | 棋盘检测 |
| piece_classifier_node | 棋子识别分类 |
| dofbot_driver_node | DOFBOT驱动 |
| arm_controller_node | 机械臂运动控制 |
| stockfish_node | Stockfish AI引擎 |
| game_manager_node | 游戏流程管理 |

## 📚 文档

- [完整使用指南](ROS2_COMPLETE_GUIDE.md)
- [迁移报告](ROS2_MIGRATION_REPORT.md)
- [测试报告](ROS2_TEST_REPORT.md)
- [项目规划](DOFBOT_Chess_Robot_项目规划文档.md)

## 🔧 开发

### 编译单个包

```bash
colcon build --packages-select chess_vision
```

### 运行单个节点

```bash
ros2 run chess_vision camera_node
ros2 run chess_engine stockfish_node
```

### 查看话题

```bash
ros2 topic list
ros2 topic echo /chess/board_state
```

## 🎮 Launch参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| sim | false | 仿真模式开关 |
| difficulty | medium | AI难度: beginner/easy/medium/hard/expert |
| camera_device | 0 | 摄像头设备ID |
| detection_method | aruco | 检测方法: edge/aruco |

## 🧪 测试

```bash
# 运行所有测试
colcon test

# 快速验证
./test_quick_reference.sh

# 检查包
ros2 pkg list | grep chess
```

## 📊 测试结果

- ✅ 包数量: 6
- ✅ 节点数量: 7
- ✅ 编译时间: 3.78s
- ✅ 测试通过率: 100%

## 🤝 贡献

欢迎贡献代码！请先阅读[贡献指南](CONTRIBUTING.md)。

## 📄 许可证

本项目采用MIT许可证 - 详见[LICENSE](LICENSE)文件

## 🙏 致谢

- [ROS2](https://docs.ros.org/en/humble/) - 机器人操作系统
- [Stockfish](https://stockfishchess.org/) - 开源国际象棋引擎
- [DOFBOT](https://github.com/YahboomTechnology/DOFBOT-Pro) - 机械臂平台

## 📧 联系方式

- 项目主页: https://github.com/YOUR_USERNAME/dofbot-chess-robot-ros2
- 问题反馈: https://github.com/YOUR_USERNAME/dofbot-chess-robot-ros2/issues

---

**🎉 ROS2迁移完成 - 系统就绪！**
