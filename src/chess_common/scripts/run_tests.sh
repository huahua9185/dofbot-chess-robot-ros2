#!/bin/bash

# DOFBOT 国际象棋机器人 - 一键测试脚本

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo ""
    echo "=========================================="
    echo -e "${GREEN}$1${NC}"
    echo "=========================================="
    echo ""
}

# 检查ROS环境
check_ros_env() {
    if [ -z "$ROS_DISTRO" ]; then
        print_error "ROS环境未设置, 请先执行: source devel/setup.bash"
        return 1
    fi
    print_success "ROS环境已设置 ($ROS_DISTRO)"
    return 0
}

# 测试相机
test_camera() {
    local mode=$1
    print_header "测试相机"

    if [ "$mode" == "sim" ]; then
        print_info "仿真模式: 跳过相机测试"
        return 0
    fi

    print_info "运行相机测试..."
    python3 test_camera.py --mode all

    if [ $? -eq 0 ]; then
        print_success "相机测试通过"
        return 0
    else
        print_error "相机测试失败"
        return 1
    fi
}

# 测试机械臂
test_arm() {
    local mode=$1
    print_header "测试机械臂"

    if [ "$mode" == "sim" ]; then
        print_info "运行机械臂测试 (仿真模式)..."
        python3 test_arm.py --simulation --mode all
    else
        print_info "运行机械臂测试 (实物模式)..."
        python3 test_arm.py --mode all
    fi

    if [ $? -eq 0 ]; then
        print_success "机械臂测试通过"
        return 0
    else
        print_error "机械臂测试失败"
        return 1
    fi
}

# 测试视觉识别
test_vision() {
    print_header "测试视觉识别"

    print_info "运行棋盘检测测试..."
    rosrun chess_vision test_board_detection.py

    if [ $? -ne 0 ]; then
        print_error "棋盘检测测试失败"
        return 1
    fi

    print_success "视觉识别测试通过"
    return 0
}

# 测试AI引擎
test_engine() {
    print_header "测试AI引擎"

    print_info "运行Stockfish引擎测试..."
    rosrun chess_engine test_stockfish.py

    if [ $? -eq 0 ]; then
        print_success "AI引擎测试通过"
        return 0
    else
        print_error "AI引擎测试失败"
        return 1
    fi
}

# 测试坐标映射
test_coordinates() {
    print_header "测试坐标映射"

    print_info "运行坐标映射验证..."
    python3 coordinate_mapper.py --mode all

    if [ $? -eq 0 ]; then
        print_success "坐标映射测试通过"
        return 0
    else
        print_error "坐标映射测试失败"
        return 1
    fi
}

# 运行所有测试
run_all_tests() {
    local mode=$1
    print_header "运行所有测试 (模式: $mode)"

    local total=0
    local passed=0
    local failed=0

    # 测试列表
    declare -a tests=("camera" "arm" "engine")

    if [ "$mode" != "sim" ]; then
        tests+=("vision")
    fi

    for test in "${tests[@]}"; do
        total=$((total + 1))
        case $test in
            camera)
                test_camera $mode
                ;;
            arm)
                test_arm $mode
                ;;
            vision)
                test_vision
                ;;
            engine)
                test_engine
                ;;
            coordinates)
                test_coordinates
                ;;
        esac

        if [ $? -eq 0 ]; then
            passed=$((passed + 1))
        else
            failed=$((failed + 1))
        fi

        echo ""
    done

    # 显示测试汇总
    print_header "测试结果汇总"
    echo "总测试数: $total"
    echo -e "${GREEN}通过: $passed${NC}"
    echo -e "${RED}失败: $failed${NC}"

    if [ $failed -eq 0 ]; then
        print_success "所有测试通过! ✅"
        return 0
    else
        print_error "有测试失败 ❌"
        return 1
    fi
}

# 快速健康检查
quick_health_check() {
    print_header "快速健康检查"

    # 检查ROS master
    print_info "检查ROS master..."
    if rostopic list &> /dev/null; then
        print_success "ROS master运行中"
    else
        print_error "ROS master未运行, 请先启动: roscore"
        return 1
    fi

    # 检查摄像头
    print_info "检查摄像头..."
    if ls /dev/video* &> /dev/null; then
        print_success "摄像头设备存在: $(ls /dev/video*)"
    else
        print_warning "未检测到摄像头设备"
    fi

    # 检查机械臂串口
    print_info "检查机械臂串口..."
    if ls /dev/ttyUSB* &> /dev/null; then
        print_success "串口设备存在: $(ls /dev/ttyUSB*)"
    else
        print_warning "未检测到串口设备 (仿真模式不需要)"
    fi

    # 检查关键节点
    print_info "检查关键ROS节点..."
    local nodes=$(rosnode list 2>/dev/null)
    if [ -n "$nodes" ]; then
        print_success "活动节点数: $(echo "$nodes" | wc -l)"
    else
        print_warning "暂无活动节点"
    fi

    print_success "健康检查完成"
}

# 显示菜单
show_menu() {
    print_header "DOFBOT 国际象棋机器人 - 测试工具"

    echo "请选择测试选项:"
    echo ""
    echo "  1) 快速健康检查"
    echo "  2) 测试相机"
    echo "  3) 测试机械臂 (仿真)"
    echo "  4) 测试机械臂 (实物)"
    echo "  5) 测试视觉识别"
    echo "  6) 测试AI引擎"
    echo "  7) 测试坐标映射"
    echo "  8) 运行所有测试 (仿真)"
    echo "  9) 运行所有测试 (实物)"
    echo "  0) 退出"
    echo ""
    read -p "输入选项 [0-9]: " choice

    case $choice in
        1)
            quick_health_check
            ;;
        2)
            test_camera "real"
            ;;
        3)
            test_arm "sim"
            ;;
        4)
            test_arm "real"
            ;;
        5)
            test_vision
            ;;
        6)
            test_engine
            ;;
        7)
            test_coordinates
            ;;
        8)
            run_all_tests "sim"
            ;;
        9)
            run_all_tests "real"
            ;;
        0)
            print_info "退出测试工具"
            exit 0
            ;;
        *)
            print_error "无效选项"
            ;;
    esac
}

# 主函数
main() {
    # 检查ROS环境
    check_ros_env
    if [ $? -ne 0 ]; then
        exit 1
    fi

    # 切换到脚本目录
    SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
    cd "$SCRIPT_DIR"

    # 如果有命令行参数,直接执行对应测试
    if [ $# -gt 0 ]; then
        case $1 in
            --quick)
                quick_health_check
                ;;
            --camera)
                test_camera "real"
                ;;
            --arm-sim)
                test_arm "sim"
                ;;
            --arm-real)
                test_arm "real"
                ;;
            --vision)
                test_vision
                ;;
            --engine)
                test_engine
                ;;
            --coordinates)
                test_coordinates
                ;;
            --all-sim)
                run_all_tests "sim"
                ;;
            --all-real)
                run_all_tests "real"
                ;;
            --help)
                echo "用法: $0 [选项]"
                echo ""
                echo "选项:"
                echo "  --quick         快速健康检查"
                echo "  --camera        测试相机"
                echo "  --arm-sim       测试机械臂 (仿真)"
                echo "  --arm-real      测试机械臂 (实物)"
                echo "  --vision        测试视觉识别"
                echo "  --engine        测试AI引擎"
                echo "  --coordinates   测试坐标映射"
                echo "  --all-sim       运行所有测试 (仿真)"
                echo "  --all-real      运行所有测试 (实物)"
                echo "  --help          显示帮助信息"
                echo ""
                echo "无参数运行将显示交互式菜单"
                ;;
            *)
                print_error "未知选项: $1"
                print_info "使用 --help 查看帮助"
                exit 1
                ;;
        esac
    else
        # 交互式菜单
        while true; do
            show_menu
            echo ""
            read -p "按Enter键继续..." dummy
        done
    fi
}

# 运行主函数
main "$@"
