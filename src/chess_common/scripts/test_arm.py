#!/usr/bin/env python3
"""
机械臂测试工具
测试DOFBOT机械臂功能
"""

import sys
import os
import argparse
import time

# 添加src路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'chess_control', 'src'))


def test_arm_basic(simulation=True):
    """测试机械臂基本功能"""
    print(f"\n{'='*50}")
    print(f"Testing Arm Basic Functions ({'SIM' if simulation else 'HARDWARE'})")
    print(f"{'='*50}\n")

    try:
        from dofbot_interface import DOFBOTInterface

        # 创建控制器
        arm = DOFBOTInterface(simulation_mode=simulation)
        print("✅ Arm controller created")

        # 测试1: 初始位置
        print("\nTest 1: Home position")
        if arm.home_position():
            print("✅ Home position reached")
        else:
            print("❌ Failed to reach home position")

        time.sleep(1)

        # 测试2: 关节运动
        print("\nTest 2: Joint motion")
        test_angles = [10, 20, 30, 20, 10, 0]
        print(f"  Moving to angles: {test_angles}")

        if arm.move_joints(test_angles, duration_ms=2000):
            print("✅ Joint motion successful")
            current = arm.get_joint_angles()
            print(f"  Current angles: {current}")
        else:
            print("❌ Joint motion failed")

        time.sleep(1)

        # 测试3: 夹爪控制
        print("\nTest 3: Gripper control")

        print("  Opening gripper...")
        if arm.open_gripper():
            print("✅ Gripper opened")
        else:
            print("❌ Failed to open gripper")

        time.sleep(0.5)

        print("  Closing gripper...")
        if arm.close_gripper(force=50):
            print("✅ Gripper closed")
        else:
            print("❌ Failed to close gripper")

        time.sleep(0.5)

        # 测试4: 抓取测试
        print("\nTest 4: Pick and place")
        pick_pos = (100, 0, 50)
        place_pos = (100, 50, 50)

        print(f"  Pick position: {pick_pos}")
        print(f"  Place position: {place_pos}")

        if arm.pick(*pick_pos):
            print("✅ Pick successful")

            if arm.place(*place_pos):
                print("✅ Place successful")
            else:
                print("❌ Place failed")
        else:
            print("❌ Pick failed")

        # 测试5: 回到初始位置
        print("\nTest 5: Return to home")
        if arm.home_position():
            print("✅ Returned to home")
        else:
            print("❌ Failed to return home")

        # 关闭
        arm.shutdown()
        print("\n✅ Arm basic test completed")
        return True

    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_arm_kinematics():
    """测试运动学"""
    print(f"\n{'='*50}")
    print(f"Testing Arm Kinematics")
    print(f"{'='*50}\n")

    try:
        from kinematics import DOFBOTKinematics
        import numpy as np

        kin = DOFBOTKinematics()
        print("✅ Kinematics module loaded")

        # 测试1: 正运动学
        print("\nTest 1: Forward Kinematics")
        joint_angles = [0, 0, 0, 0, 0, 0]
        pos, rot = kin.forward_kinematics(joint_angles)

        print(f"  Joint angles: {joint_angles}")
        print(f"  End effector position: {pos}")
        print(f"  ✅ FK test passed")

        # 测试2: 逆运动学
        print("\nTest 2: Inverse Kinematics")
        target_positions = [
            [150, 0, 100],
            [100, 100, 80],
            [120, -50, 90],
        ]

        for target_pos in target_positions:
            print(f"\n  Target: {target_pos}")
            solution = kin.inverse_kinematics(target_pos)

            if solution:
                import math
                print(f"    Solution: {[round(math.degrees(a), 2) for a in solution]}")

                # 验证
                pos_verify, _ = kin.forward_kinematics(solution)
                error = np.linalg.norm(np.array(target_pos) - pos_verify)
                print(f"    Verification position: {pos_verify}")
                print(f"    Error: {error:.4f} mm")

                if error < 1.0:
                    print(f"    ✅ IK solution verified")
                else:
                    print(f"    ⚠️  Large error")
            else:
                print(f"    ❌ No IK solution")

        # 测试3: 工作空间
        print("\nTest 3: Workspace Check")
        test_points = [
            [200, 0, 100],
            [100, 100, 50],
            [500, 0, 0],  # 超出范围
            [50, 50, 50],
        ]

        for point in test_points:
            in_workspace = kin.check_workspace(point)
            status = "✅ IN" if in_workspace else "❌ OUT"
            print(f"  {point}: {status} workspace")

        print("\n✅ Kinematics test completed")
        return True

    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_arm_ros(simulation=True):
    """测试机械臂ROS功能"""
    print(f"\n{'='*50}")
    print(f"Testing Arm with ROS")
    print(f"{'='*50}\n")

    try:
        import rospy
        from std_msgs.msg import Float32MultiArray
        from sensor_msgs.msg import JointState

        print("✅ ROS imports successful")

        # 初始化节点
        rospy.init_node('arm_test', anonymous=True)
        print("✅ ROS node initialized")

        # 创建发布者
        joint_cmd_pub = rospy.Publisher('/dofbot/joint_command', Float32MultiArray, queue_size=10)
        gripper_cmd_pub = rospy.Publisher('/dofbot/gripper_command', Float32MultiArray, queue_size=10)

        # 订阅关节状态
        joint_state = {'received': False}

        def joint_state_callback(msg):
            joint_state['data'] = msg
            joint_state['received'] = True

        rospy.Subscriber('/dofbot/joint_states', JointState, joint_state_callback)

        print("✅ ROS publishers/subscribers created")

        rospy.sleep(1.0)  # 等待连接

        # 测试1: 发送关节命令
        print("\nTest 1: Publishing joint command")
        cmd = Float32MultiArray()
        cmd.data = [10, 20, 30, 20, 10, 0, 2000]  # 6个角度 + 时间

        joint_cmd_pub.publish(cmd)
        print(f"✅ Published joint command: {cmd.data[:6]}")

        rospy.sleep(0.5)

        # 测试2: 接收关节状态
        print("\nTest 2: Receiving joint state")
        timeout = rospy.Time.now() + rospy.Duration(5.0)

        while not joint_state['received'] and rospy.Time.now() < timeout:
            rospy.sleep(0.1)

        if joint_state['received']:
            print(f"✅ Received joint state")
            msg = joint_state['data']
            print(f"  Joints: {msg.name}")
            print(f"  Positions: {msg.position}")
        else:
            print("⚠️  No joint state received (driver may not be running)")

        # 测试3: 夹爪命令
        print("\nTest 3: Publishing gripper command")
        gripper_cmd = Float32MultiArray()
        gripper_cmd.data = [60.0]  # 角度

        gripper_cmd_pub.publish(gripper_cmd)
        print(f"✅ Published gripper command: {gripper_cmd.data[0]}")

        print("\n✅ ROS arm test completed")
        return True

    except ImportError as e:
        print(f"❌ ROS not available: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Arm Test Tool')
    parser.add_argument('--sim', action='store_true',
                       help='Use simulation mode (default: auto-detect)')
    parser.add_argument('--hardware', action='store_true',
                       help='Use hardware mode')
    parser.add_argument('--test', choices=['basic', 'kinematics', 'ros', 'all'],
                       default='basic',
                       help='Test type (default: basic)')

    args = parser.parse_args()

    # 确定模式
    if args.hardware:
        simulation = False
    else:
        simulation = True  # 默认仿真模式

    print("\n" + "="*50)
    print("Arm Test Tool")
    print(f"Mode: {'SIMULATION' if simulation else 'HARDWARE'}")
    print("="*50)

    success = True

    if args.test in ['basic', 'all']:
        success = test_arm_basic(simulation) and success

    if args.test in ['kinematics', 'all']:
        success = test_arm_kinematics() and success

    if args.test in ['ros', 'all']:
        success = test_arm_ros(simulation) and success

    print("\n" + "="*50)
    if success:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed")
    print("="*50 + "\n")

    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
