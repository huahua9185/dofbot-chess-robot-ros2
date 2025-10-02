#!/bin/bash
# ROS2系统快速测试参考

echo "DOFBOT国际象棋机器人 - ROS2快速测试"
echo "======================================"
echo ""

# Source环境
source /opt/ros/humble/setup.bash
source install/setup.bash

echo "1. 验证包安装"
echo "   命令: ros2 pkg list | grep chess"
ros2 pkg list | grep chess
echo ""

echo "2. 检查可执行节点"
echo "   chess_vision: $(ros2 pkg executables chess_vision | wc -l) 个节点"
echo "   chess_control: $(ros2 pkg executables chess_control | wc -l) 个节点"
echo "   chess_engine: $(ros2 pkg executables chess_engine | wc -l) 个节点"
echo "   chess_coordinator: $(ros2 pkg executables chess_coordinator | wc -l) 个节点"
echo ""

echo "3. 验证消息接口"
echo "   消息: $(ros2 interface list | grep chess_msgs/msg | wc -l) 个"
echo "   服务: $(ros2 interface list | grep chess_msgs/srv | wc -l) 个"
echo "   动作: $(ros2 interface list | grep chess_msgs/action | wc -l) 个"
echo ""

echo "4. Launch文件"
echo "   主系统: ros2 launch chess_coordinator chess_robot.launch.py"
echo "   视觉系统: ros2 launch chess_vision vision.launch.py"
echo "   控制系统: ros2 launch chess_control control.launch.py"
echo ""

echo "5. 测试单个节点 (示例)"
echo "   ros2 run chess_vision camera_node"
echo "   ros2 run chess_engine stockfish_node"
echo ""

echo "✅ 测试环境准备就绪"
