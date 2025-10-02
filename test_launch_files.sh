#!/bin/bash

# ROS 2 Launch 文件测试脚本
# 验证所有launch文件语法正确性

echo "================================"
echo "ROS 2 Launch 文件测试"
echo "================================"
echo ""

# Source ROS 2环境
source /opt/ros/humble/setup.bash
source ~/chess/chess_robot_ros2_ws/install/setup.bash

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试计数
TOTAL=0
PASSED=0
FAILED=0

# 测试函数
test_launch() {
    local package=$1
    local launch_file=$2
    local description=$3

    TOTAL=$((TOTAL + 1))
    echo -n "测试 $description ... "

    # 使用--show-args来测试launch文件语法
    if timeout 5 ros2 launch $package $launch_file --show-args &>/dev/null; then
        echo -e "${GREEN}✓ 通过${NC}"
        PASSED=$((PASSED + 1))
    else
        echo -e "${RED}✗ 失败${NC}"
        FAILED=$((FAILED + 1))
    fi
}

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "1. 视觉系统 Launch 文件测试"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

test_launch "chess_vision" "camera.launch.py" "摄像头启动"
test_launch "chess_vision" "vision.launch.py" "完整视觉系统"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "2. AI引擎 Launch 文件测试"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

test_launch "chess_engine" "stockfish.launch.py" "Stockfish AI引擎"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "3. 机械臂控制 Launch 文件测试"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

test_launch "chess_control" "dofbot_driver.launch.py" "DOFBOT驱动"
test_launch "chess_control" "arm_control.launch.py" "完整机械臂控制"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "4. 游戏协调 Launch 文件测试"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

test_launch "chess_coordinator" "game_manager.launch.py" "游戏管理器"
test_launch "chess_coordinator" "chess_robot.launch.py" "完整系统"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "5. 工具模块 Launch 文件测试"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

test_launch "chess_common" "coordinate_test.launch.py" "坐标转换测试"

echo ""
echo "================================"
echo "测试总结"
echo "================================"
echo "总计: $TOTAL"
echo -e "${GREEN}通过: $PASSED${NC}"
echo -e "${RED}失败: $FAILED${NC}"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ 所有launch文件测试通过！${NC}"
    exit 0
else
    echo -e "${RED}✗ 部分launch文件测试失败${NC}"
    exit 1
fi
