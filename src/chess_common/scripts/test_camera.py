#!/usr/bin/env python3
"""
摄像头测试工具
测试摄像头功能和参数
"""

import cv2
import sys
import argparse
import time
import os


def find_available_camera():
    """自动检测可用的摄像头设备"""
    # 检查/dev/video*设备
    available_devices = []
    for i in range(10):  # 检查video0到video9
        device_path = f'/dev/video{i}'
        if os.path.exists(device_path):
            # 尝试打开设备
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                if ret and frame is not None:
                    available_devices.append(i)

    return available_devices


def test_camera_basic(device_id=0):
    """测试摄像头基本功能"""
    print(f"\n{'='*50}")
    print(f"Testing Camera Device {device_id}")
    print(f"{'='*50}\n")

    # 打开摄像头
    cap = cv2.VideoCapture(device_id)

    if not cap.isOpened():
        print(f"❌ ERROR: Failed to open camera device {device_id}")
        print("Please check:")
        print("  1. Camera is connected")
        print("  2. Device path is correct (ls /dev/video*)")
        print("  3. User has video group permission (groups $USER)")
        return False

    print("✅ Camera opened successfully")

    # 获取摄像头参数
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    print(f"\nCamera Properties:")
    print(f"  Resolution: {width}x{height}")
    print(f"  FPS: {fps}")
    print(f"  Backend: {cap.getBackendName()}")

    # 测试采集
    print("\nTesting frame capture...")
    ret, frame = cap.read()

    if not ret:
        print("❌ ERROR: Failed to capture frame")
        cap.release()
        return False

    print(f"✅ Frame captured successfully")
    print(f"  Frame shape: {frame.shape}")
    print(f"  Frame dtype: {frame.dtype}")

    # 检测是否有显示环境
    try:
        cv2.namedWindow('test', cv2.WINDOW_NORMAL)
        cv2.destroyWindow('test')
        has_display = True
    except cv2.error:
        has_display = False

    if not has_display:
        print("\n⚠️  No display available (headless mode)")
        print("Testing frame capture without GUI...")

        success_count = 0
        for i in range(10):
            ret, frame = cap.read()
            if ret and frame is not None:
                success_count += 1
                print(f"  Frame {i+1}/10: ✅ {frame.shape}")
            else:
                print(f"  Frame {i+1}/10: ❌ Failed")
            time.sleep(0.1)

        cap.release()
        print(f"\n✅ Captured {success_count}/10 frames successfully")
        return success_count >= 8

    # 显示图像
    print("\nDisplaying camera feed...")
    print("Press 'q' to quit, 's' to save snapshot")

    frame_count = 0
    try:
        while True:
            ret, frame = cap.read()

            if not ret:
                print("❌ Failed to read frame")
                break

            frame_count += 1

            # 添加信息
            cv2.putText(frame, f"Frame: {frame_count}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(frame, "Press 'q' to quit, 's' to save", (10, 70),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

            cv2.imshow('Camera Test', frame)

            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                print(f"\nQuitting... (captured {frame_count} frames)")
                break
            elif key == ord('s'):
                filename = f'camera_snapshot_{frame_count}.jpg'
                cv2.imwrite(filename, frame)
                print(f"📸 Saved snapshot: {filename}")
    except cv2.error as e:
        print(f"\n⚠️  Display error: {e}")
        print("Camera works, but GUI unavailable in this environment")
        cap.release()
        return True

    cap.release()
    cv2.destroyAllWindows()

    print("\n✅ Camera test completed successfully")
    return True


def test_camera_settings(device_id=0):
    """测试摄像头参数设置"""
    print(f"\n{'='*50}")
    print(f"Testing Camera Settings")
    print(f"{'='*50}\n")

    cap = cv2.VideoCapture(device_id)

    if not cap.isOpened():
        print(f"❌ Failed to open camera {device_id}")
        return False

    # 测试分辨率设置
    test_resolutions = [
        (640, 480),
        (800, 600),
        (1280, 720),
        (1920, 1080)
    ]

    print("Testing resolutions:")
    for width, height in test_resolutions:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

        actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        status = "✅" if (actual_width == width and actual_height == height) else "⚠️"
        print(f"  {status} {width}x{height} -> {actual_width}x{actual_height}")

    # 测试其他参数
    print("\nOther properties:")

    properties = {
        'Brightness': cv2.CAP_PROP_BRIGHTNESS,
        'Contrast': cv2.CAP_PROP_CONTRAST,
        'Saturation': cv2.CAP_PROP_SATURATION,
        'Exposure': cv2.CAP_PROP_EXPOSURE,
        'Auto Exposure': cv2.CAP_PROP_AUTO_EXPOSURE,
    }

    for name, prop in properties.items():
        try:
            value = cap.get(prop)
            print(f"  {name}: {value}")
        except:
            print(f"  {name}: Not supported")

    cap.release()
    print("\n✅ Camera settings test completed")
    return True


def test_camera_ros(device_id=0):
    """测试摄像头在ROS中的功能"""
    print(f"\n{'='*50}")
    print(f"Testing Camera with ROS")
    print(f"{'='*50}\n")

    try:
        import rospy
        from sensor_msgs.msg import Image
        from cv_bridge import CvBridge

        print("✅ ROS imports successful")

        # 初始化ROS节点
        rospy.init_node('camera_test', anonymous=True)
        print("✅ ROS node initialized")

        # 创建发布者
        pub = rospy.Publisher('/test/camera/image', Image, queue_size=10)
        print("✅ ROS publisher created")

        # CV Bridge
        bridge = CvBridge()

        # 打开摄像头
        cap = cv2.VideoCapture(device_id)

        if not cap.isOpened():
            print(f"❌ Failed to open camera {device_id}")
            return False

        print("\nPublishing camera frames to /test/camera/image")
        print("Run 'rostopic echo /test/camera/image' to verify")
        print("Press Ctrl+C to stop\n")

        rate = rospy.Rate(30)
        count = 0

        while not rospy.is_shutdown():
            ret, frame = cap.read()

            if not ret:
                break

            # 转换为ROS消息
            msg = bridge.cv2_to_imgmsg(frame, encoding='bgr8')
            msg.header.stamp = rospy.Time.now()
            msg.header.frame_id = 'camera_link'

            pub.publish(msg)

            count += 1
            if count % 30 == 0:
                print(f"Published {count} frames...")

            rate.sleep()

        cap.release()
        print("\n✅ ROS camera test completed")
        return True

    except ImportError as e:
        print(f"❌ ROS not available: {e}")
        print("Please source ROS workspace first")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Camera Test Tool')
    parser.add_argument('--device', type=int, default=None,
                       help='Camera device ID (default: auto-detect)')
    parser.add_argument('--test', choices=['basic', 'settings', 'ros', 'all'],
                       default='basic',
                       help='Test type (default: basic)')

    args = parser.parse_args()

    print("\n" + "="*50)
    print("Camera Test Tool")
    print("="*50)

    # 自动检测摄像头设备
    device_id = args.device
    if device_id is None:
        print("\nAuto-detecting available cameras...")
        available = find_available_camera()

        if not available:
            print("❌ No working camera devices found!")
            print("\nTroubleshooting:")
            print("  1. Check camera connection: ls /dev/video*")
            print("  2. Check permissions: groups $USER (should include 'video')")
            print("  3. Try manual device: ./test_camera.py --device 1")
            return 1

        device_id = available[0]
        print(f"✅ Found {len(available)} working camera(s): {available}")
        print(f"Using device: /dev/video{device_id}\n")

    success = True

    if args.test in ['basic', 'all']:
        success = test_camera_basic(device_id) and success

    if args.test in ['settings', 'all']:
        success = test_camera_settings(device_id) and success

    if args.test in ['ros', 'all']:
        success = test_camera_ros(device_id) and success

    print("\n" + "="*50)
    if success:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed")
    print("="*50 + "\n")

    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
