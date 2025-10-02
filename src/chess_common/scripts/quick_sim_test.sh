#!/bin/bash
# 快速仿真测试脚本

echo "=========================================="
echo "DOFBOT Chess Robot - Quick Simulation Test"
echo "=========================================="
echo ""

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

cd ~/chess/chess_robot_ws

# 检查1: 工作空间是否已构建
if [ ! -d "devel" ]; then
    echo -e "${YELLOW}工作空间未构建，开始构建...${NC}"
    catkin_make
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ 构建失败！${NC}"
        exit 1
    fi
fi

# 加载环境
source devel/setup.bash

# 检查2: ROS是否运行
if ! pgrep -x "rosmaster" > /dev/null; then
    echo -e "${YELLOW}启动roscore...${NC}"
    roscore &
    sleep 3
fi

# 检查3: 测试Python模块导入
echo -e "${YELLOW}测试Python模块...${NC}"
python3 -c "
import sys
sys.path.insert(0, 'src/chess_common/src')
sys.path.insert(0, 'src/chess_control/src')
from coordinate_transformer import CoordinateTransformer
from kinematics import DOFBOTKinematics
print('✅ 模块导入成功')
"

if [ $? -ne 0 ]; then
    echo -e "${RED}❌ 模块导入失败！${NC}"
    exit 1
fi

# 检查4: 测试坐标转换
echo -e "${YELLOW}测试坐标转换...${NC}"
cd src/chess_common/scripts
python3 -c "
import sys
sys.path.insert(0, '../src')
from coordinate_transformer import CoordinateTransformer
t = CoordinateTransformer()
pos = t.chess_square_to_world('e4')
print(f'✅ e4 -> {pos}')
"

if [ $? -ne 0 ]; then
    echo -e "${RED}❌ 坐标转换测试失败！${NC}"
    exit 1
fi

echo ""
echo -e "${GREEN}=========================================="
echo -e "✅ 所有基础测试通过！"
echo -e "==========================================${NC}"
echo ""
echo -e "${YELLOW}下一步：启动仿真系统${NC}"
echo ""
echo "运行以下命令："
echo "  cd ~/chess/chess_robot_ws"
echo "  source devel/setup.bash"
echo "  roslaunch chess_coordinator chess_robot.launch sim:=true"
echo ""
