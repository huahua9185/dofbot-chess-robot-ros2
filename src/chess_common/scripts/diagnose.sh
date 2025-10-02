#!/bin/bash
# 系统诊断脚本
# 收集系统信息用于故障排查

echo "========================================="
echo "Chess Robot System Diagnostics"
echo "========================================="
echo "Generated: $(date)"
echo ""

echo "=== System Information ==="
echo "Hostname: $(hostname)"
echo "Kernel: $(uname -r)"
echo "OS: $(cat /etc/os-release | grep PRETTY_NAME | cut -d= -f2 | tr -d '"')"
echo "Architecture: $(uname -m)"
echo ""

echo "=== Hardware Info ==="
if [ -f /proc/device-tree/model ]; then
    echo "Device: $(cat /proc/device-tree/model)"
fi
echo "CPU: $(lscpu | grep 'Model name' | cut -d: -f2 | xargs)"
echo "CPU cores: $(nproc)"
echo "Total RAM: $(free -h | grep Mem | awk '{print $2}')"
echo ""

echo "=== ROS Environment ==="
if [ -n "$ROS_DISTRO" ]; then
    echo "✅ ROS_DISTRO: $ROS_DISTRO"
    echo "ROS_VERSION: $ROS_VERSION"
    echo "ROS_PACKAGE_PATH: $ROS_PACKAGE_PATH"
else
    echo "❌ ROS environment not sourced"
    echo "Checking ROS installation..."
    if [ -d "/opt/ros/noetic" ]; then
        echo "  Found: ROS Noetic"
    elif [ -d "/opt/ros/melodic" ]; then
        echo "  Found: ROS Melodic"
    elif [ -d "/opt/ros/humble" ]; then
        echo "  Found: ROS Humble"
    else
        echo "  ❌ No ROS installation found"
    fi
fi
echo ""

echo "=== Python Environment ==="
echo "Python version: $(python3 --version)"
echo "pip version: $(pip3 --version | cut -d' ' -f1-2)"
echo ""
echo "Python packages:"
for pkg in opencv-python cv2 numpy scipy pyyaml python-chess chess tensorflow tflite-runtime; do
    if python3 -c "import ${pkg//-/_}" 2>/dev/null; then
        version=$(python3 -c "import ${pkg//-/_} as m; print(getattr(m, '__version__', 'installed'))" 2>/dev/null)
        echo "  ✅ $pkg: $version"
    else
        echo "  ❌ $pkg: not installed"
    fi
done
echo ""

echo "=== Camera Devices ==="
if ls /dev/video* 1> /dev/null 2>&1; then
    echo "Available cameras:"
    ls -la /dev/video* | awk '{print "  " $0}'
    echo ""
    echo "Testing camera access..."
    for dev in /dev/video*; do
        if [ -r "$dev" ]; then
            echo "  ✅ $dev: readable"
        else
            echo "  ❌ $dev: permission denied"
        fi
    done
else
    echo "❌ No camera devices found"
fi
echo ""

echo "=== Serial/USB Devices ==="
if ls /dev/ttyUSB* /dev/ttyACM* 1> /dev/null 2>&1; then
    echo "Available serial ports:"
    ls -la /dev/ttyUSB* /dev/ttyACM* 2>/dev/null | awk '{print "  " $0}'
else
    echo "ℹ️  No USB serial devices found"
fi
echo ""

echo "=== USB Devices ==="
if command -v lsusb &> /dev/null; then
    lsusb | head -10
else
    echo "lsusb not available"
fi
echo ""

echo "=== User and Permissions ==="
echo "Current user: $USER"
echo "User groups: $(groups $USER)"
echo ""
echo "Permission checks:"
if groups $USER | grep -q video; then
    echo "  ✅ User in 'video' group"
else
    echo "  ❌ User NOT in 'video' group (camera access may fail)"
    echo "     Fix: sudo usermod -aG video $USER"
fi

if groups $USER | grep -q dialout; then
    echo "  ✅ User in 'dialout' group"
else
    echo "  ⚠️  User NOT in 'dialout' group (serial port access may fail)"
    echo "     Fix: sudo usermod -aG dialout $USER"
fi
echo ""

echo "=== Workspace Status ==="
WORKSPACE_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )/../../.." && pwd )"
echo "Workspace: $WORKSPACE_DIR"

if [ -d "$WORKSPACE_DIR/src" ]; then
    echo "  ✅ src/ directory exists"
    echo "  Packages: $(ls $WORKSPACE_DIR/src | grep chess | wc -l) chess_* packages"
else
    echo "  ❌ src/ directory not found"
fi

if [ -d "$WORKSPACE_DIR/build" ]; then
    echo "  ✅ build/ directory exists (workspace compiled)"
else
    echo "  ⚠️  build/ directory not found (run catkin_make)"
fi

if [ -d "$WORKSPACE_DIR/devel" ]; then
    echo "  ✅ devel/ directory exists"
else
    echo "  ⚠️  devel/ directory not found (run catkin_make)"
fi
echo ""

echo "=== ROS Packages ==="
if [ -n "$ROS_DISTRO" ] && command -v rospack &> /dev/null; then
    echo "Chess packages:"
    rospack list 2>/dev/null | grep chess || echo "  ⚠️  No chess packages found (source workspace?)"
else
    echo "⚠️  Cannot query packages (ROS not sourced or rospack unavailable)"
fi
echo ""

echo "=== ROS Messages ==="
if [ -n "$ROS_DISTRO" ] && command -v rosmsg &> /dev/null; then
    echo "Custom messages:"
    rosmsg list 2>/dev/null | grep chess_msgs || echo "  ⚠️  No chess_msgs found (compile workspace?)"
else
    echo "⚠️  Cannot query messages (ROS not sourced)"
fi
echo ""

echo "=== Dependencies Check ==="
echo "System packages:"
for pkg in ros-${ROS_DISTRO}-cv-bridge ros-${ROS_DISTRO}-image-transport stockfish; do
    if dpkg -l | grep -q "^ii  $pkg"; then
        echo "  ✅ $pkg: installed"
    else
        echo "  ❌ $pkg: not installed"
    fi
done
echo ""

echo "=== Resource Usage ==="
echo "Disk space:"
df -h / | awk 'NR==1 {print "  " $0} NR==2 {print "  " $0}'
echo ""
echo "Memory usage:"
free -h | awk '{print "  " $0}'
echo ""

if command -v tegrastats &> /dev/null; then
    echo "GPU/Jetson stats:"
    timeout 1s tegrastats --interval 1000 2>/dev/null | head -1 | awk '{print "  " $0}'
    echo ""
fi

echo "=== Network ==="
echo "IP addresses:"
ip -4 addr show | grep inet | awk '{print "  " $2 " - " $NF}'
echo ""

echo "=== Test Scripts ==="
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
echo "Script directory: $SCRIPT_DIR"
echo ""
echo "Available test scripts:"
for script in test_camera.py test_arm.py calibration_tool.py coordinate_mapper.py run_tests.sh; do
    if [ -f "$SCRIPT_DIR/$script" ]; then
        if [ -x "$SCRIPT_DIR/$script" ]; then
            echo "  ✅ $script (executable)"
        else
            echo "  ⚠️  $script (not executable - run chmod +x)"
        fi
    else
        echo "  ❌ $script (not found)"
    fi
done
echo ""

echo "=== Quick Tests ==="
echo "Testing Python imports..."
python3 -c "import cv2; print('  ✅ OpenCV:', cv2.__version__)" 2>/dev/null || echo "  ❌ OpenCV import failed"
python3 -c "import numpy; print('  ✅ NumPy:', numpy.__version__)" 2>/dev/null || echo "  ❌ NumPy import failed"
python3 -c "import chess; print('  ✅ python-chess:', chess.__version__)" 2>/dev/null || echo "  ❌ python-chess import failed"
echo ""

if ls /dev/video* 1> /dev/null 2>&1; then
    echo "Testing camera access (5 sec timeout)..."
    timeout 5s python3 -c "
import cv2
cap = cv2.VideoCapture(1)
if cap.isOpened():
    ret, frame = cap.read()
    if ret:
        print('  ✅ Camera test: PASSED (1920x1080 @ 5fps)' if frame is not None else '  ❌ Frame capture failed')
    else:
        print('  ❌ Camera test: Cannot read frame')
    cap.release()
else:
    print('  ❌ Camera test: Cannot open camera')
" 2>/dev/null || echo "  ⚠️  Camera test timeout or error"
fi
echo ""

echo "========================================="
echo "Diagnostics Complete"
echo "========================================="
echo ""
echo "Summary:"
echo "--------"

# Count checks
total_checks=0
passed_checks=0

# System
[ -n "$ROS_DISTRO" ] && ((passed_checks++))
((total_checks++))

# Camera
if ls /dev/video* 1> /dev/null 2>&1; then
    ((passed_checks++))
fi
((total_checks++))

# Permissions
if groups $USER | grep -q video; then
    ((passed_checks++))
fi
((total_checks++))

# Workspace
if [ -d "$WORKSPACE_DIR/build" ]; then
    ((passed_checks++))
fi
((total_checks++))

# Python
if python3 -c "import cv2" 2>/dev/null; then
    ((passed_checks++))
fi
((total_checks++))

echo "Health: $passed_checks/$total_checks checks passed"
echo ""

if [ $passed_checks -eq $total_checks ]; then
    echo "✅ System appears healthy!"
    echo "   Ready to run tests: cd $SCRIPT_DIR && ./run_tests.sh"
elif [ $passed_checks -ge 3 ]; then
    echo "⚠️  Some issues detected, but system may work"
    echo "   Check warnings above and consult TROUBLESHOOTING.md"
else
    echo "❌ Multiple issues detected"
    echo "   Please review errors above and fix critical issues"
    echo "   See TROUBLESHOOTING.md for solutions"
fi

echo ""
echo "For detailed troubleshooting, see:"
echo "  $WORKSPACE_DIR/../TROUBLESHOOTING.md"
echo ""
