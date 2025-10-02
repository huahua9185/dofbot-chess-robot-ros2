#!/usr/bin/env python3
"""
DOFBOT机械臂控制接口封装
封装DOFBOT官方SDK,提供统一的控制接口
"""

import logging
import time
import numpy as np


class DOFBOTInterface:
    """
    DOFBOT机械臂控制接口

    注意: 这是一个模板实现,需要根据实际的DOFBOT SDK进行调整
    """

    def __init__(self, simulation_mode=False):
        """
        初始化DOFBOT控制器

        Args:
            simulation_mode: 是否为仿真模式
        """
        self.simulation_mode = simulation_mode

        # 关节限位(度)
        self.joint_limits = {
            1: (-90, 90),
            2: (-90, 90),
            3: (-90, 90),
            4: (-90, 90),
            5: (-90, 90),
            6: (-180, 180)  # 夹爪
        }

        # 当前关节角度
        self.current_joint_angles = [0.0] * 6

        # 夹爪状态
        self.gripper_open_angle = 0    # 完全张开
        self.gripper_close_angle = 90   # 完全闭合

        if not simulation_mode:
            try:
                # 尝试导入DOFBOT官方库
                # from Arm_Lib import Arm_Device
                # self.arm = Arm_Device()
                logging.info("DOFBOT hardware initialized")
            except ImportError:
                logging.error("DOFBOT library not found. Please install Arm_Lib")
                logging.info("Falling back to simulation mode")
                self.simulation_mode = True
                self.arm = None
        else:
            logging.info("DOFBOT running in simulation mode")
            self.arm = None

    def move_joints(self, angles, duration_ms=500):
        """
        移动到指定关节角度

        Args:
            angles: list of 6 joint angles (degrees)
            duration_ms: 运动时间(毫秒)

        Returns:
            bool: 是否成功
        """
        if len(angles) != 6:
            logging.error(f"Expected 6 joint angles, got {len(angles)}")
            return False

        # 检查关节限位
        for i, angle in enumerate(angles):
            joint_id = i + 1
            min_angle, max_angle = self.joint_limits[joint_id]

            if angle < min_angle or angle > max_angle:
                logging.error(f"Joint {joint_id} angle {angle} out of limits [{min_angle}, {max_angle}]")
                return False

        if self.simulation_mode:
            # 仿真模式:直接更新角度
            logging.info(f"[SIM] Moving joints to {angles} in {duration_ms}ms")
            time.sleep(duration_ms / 1000.0)
            self.current_joint_angles = list(angles)
            return True
        else:
            try:
                # 实际硬件控制
                # self.arm.Arm_serial_servo_write6(
                #     int(angles[0]), int(angles[1]), int(angles[2]),
                #     int(angles[3]), int(angles[4]), int(angles[5]),
                #     int(duration_ms)
                # )
                logging.info(f"Moving joints to {angles}")
                time.sleep(duration_ms / 1000.0)
                self.current_joint_angles = list(angles)
                return True
            except Exception as e:
                logging.error(f"Failed to move joints: {e}")
                return False

    def move_single_joint(self, joint_id, angle, duration_ms=500):
        """
        移动单个关节

        Args:
            joint_id: 关节ID (1-6)
            angle: 目标角度(度)
            duration_ms: 运动时间(毫秒)

        Returns:
            bool: 是否成功
        """
        if joint_id < 1 or joint_id > 6:
            logging.error(f"Invalid joint ID: {joint_id}")
            return False

        # 检查限位
        min_angle, max_angle = self.joint_limits[joint_id]
        if angle < min_angle or angle > max_angle:
            logging.error(f"Joint {joint_id} angle {angle} out of limits [{min_angle}, {max_angle}]")
            return False

        if self.simulation_mode:
            logging.info(f"[SIM] Moving joint {joint_id} to {angle}°")
            time.sleep(duration_ms / 1000.0)
            self.current_joint_angles[joint_id - 1] = angle
            return True
        else:
            try:
                # self.arm.Arm_serial_servo_write(joint_id, int(angle), int(duration_ms))
                logging.info(f"Moving joint {joint_id} to {angle}°")
                time.sleep(duration_ms / 1000.0)
                self.current_joint_angles[joint_id - 1] = angle
                return True
            except Exception as e:
                logging.error(f"Failed to move joint {joint_id}: {e}")
                return False

    def get_joint_angles(self):
        """
        读取当前关节角度

        Returns:
            list: 6个关节的当前角度
        """
        if self.simulation_mode:
            return self.current_joint_angles
        else:
            try:
                # angles = []
                # for i in range(1, 7):
                #     angle = self.arm.Arm_serial_servo_read(i)
                #     angles.append(angle)
                # return angles
                return self.current_joint_angles
            except Exception as e:
                logging.error(f"Failed to read joint angles: {e}")
                return self.current_joint_angles

    def gripper_control(self, angle):
        """
        控制夹爪

        Args:
            angle: 夹爪角度 (0=完全张开, 90=完全闭合)

        Returns:
            bool: 是否成功
        """
        # 限制夹爪角度范围
        angle = max(0, min(180, angle))

        if self.simulation_mode:
            logging.info(f"[SIM] Setting gripper to {angle}°")
            time.sleep(0.3)
            self.current_joint_angles[5] = angle
            return True
        else:
            try:
                # 夹爪通常是第6个舵机
                # self.arm.Arm_serial_servo_write(6, int(angle), 500)
                logging.info(f"Setting gripper to {angle}°")
                time.sleep(0.3)
                self.current_joint_angles[5] = angle
                return True
            except Exception as e:
                logging.error(f"Failed to control gripper: {e}")
                return False

    def open_gripper(self):
        """张开夹爪"""
        return self.gripper_control(self.gripper_open_angle)

    def close_gripper(self, force=50):
        """
        闭合夹爪

        Args:
            force: 夹持力度 (0-100),映射到角度
        """
        # 将力度映射到角度
        angle = self.gripper_open_angle + (self.gripper_close_angle - self.gripper_open_angle) * force / 100.0
        return self.gripper_control(angle)

    def pick(self, x, y, z, approach_height=50, pick_height=10):
        """
        执行抓取动作

        Args:
            x, y, z: 目标位置(mm)
            approach_height: 接近高度偏移(mm)
            pick_height: 抓取高度偏移(mm)

        Returns:
            bool: 是否成功
        """
        logging.info(f"Picking at ({x}, {y}, {z})")

        # 1. 移动到上方
        if not self.move_to_position(x, y, z + approach_height):
            logging.error("Failed to move to approach position")
            return False
        time.sleep(0.5)

        # 2. 张开夹爪
        if not self.open_gripper():
            logging.error("Failed to open gripper")
            return False
        time.sleep(0.3)

        # 3. 下降到抓取高度
        if not self.move_to_position(x, y, z + pick_height):
            logging.error("Failed to move to pick position")
            return False
        time.sleep(0.5)

        # 4. 夹紧
        if not self.close_gripper(force=60):
            logging.error("Failed to close gripper")
            return False
        time.sleep(0.5)

        # 5. 提升
        if not self.move_to_position(x, y, z + approach_height):
            logging.error("Failed to lift")
            return False
        time.sleep(0.5)

        logging.info("Pick completed successfully")
        return True

    def place(self, x, y, z, approach_height=50, place_height=10):
        """
        执行放置动作

        Args:
            x, y, z: 目标位置(mm)
            approach_height: 接近高度偏移(mm)
            place_height: 放置高度偏移(mm)

        Returns:
            bool: 是否成功
        """
        logging.info(f"Placing at ({x}, {y}, {z})")

        # 1. 移动到上方
        if not self.move_to_position(x, y, z + approach_height):
            logging.error("Failed to move to approach position")
            return False
        time.sleep(0.5)

        # 2. 下降到放置高度
        if not self.move_to_position(x, y, z + place_height):
            logging.error("Failed to move to place position")
            return False
        time.sleep(0.5)

        # 3. 松开夹爪
        if not self.open_gripper():
            logging.error("Failed to open gripper")
            return False
        time.sleep(0.3)

        # 4. 提升
        if not self.move_to_position(x, y, z + approach_height):
            logging.error("Failed to lift")
            return False
        time.sleep(0.3)

        logging.info("Place completed successfully")
        return True

    def move_to_position(self, x, y, z, pitch=90, roll=0, yaw=0):
        """
        移动到笛卡尔空间位置

        Args:
            x, y, z: 目标位置(mm)
            pitch, roll, yaw: 姿态角度(度)

        Returns:
            bool: 是否成功

        注意: 需要运动学求解器
        """
        # 这里需要调用逆运动学求解
        # 由于逆运动学实现较复杂,这里先用占位符
        logging.warning("move_to_position: IK solver not implemented yet")

        # TODO: 调用运动学求解器
        # from kinematics import inverse_kinematics
        # joint_angles = inverse_kinematics(x, y, z, pitch, roll, yaw)
        # if joint_angles:
        #     return self.move_joints(joint_angles)

        # 临时实现:只在仿真模式下返回True
        if self.simulation_mode:
            logging.info(f"[SIM] Moving to position ({x}, {y}, {z})")
            time.sleep(0.5)
            return True

        return False

    def home_position(self):
        """回到初始位置"""
        home_angles = [0, 0, 0, 0, 0, 0]
        logging.info("Moving to home position")
        return self.move_joints(home_angles, duration_ms=2000)

    def get_current_position(self):
        """
        获取当前末端位置

        Returns:
            tuple: (x, y, z, pitch, roll, yaw) 或 None

        注意: 需要正运动学
        """
        # TODO: 实现正运动学
        logging.warning("get_current_position: FK solver not implemented yet")
        return None

    def emergency_stop(self):
        """紧急停止"""
        logging.warning("EMERGENCY STOP!")

        if not self.simulation_mode and self.arm:
            try:
                # 停止所有运动
                # self.arm.Arm_serial_servo_stop()
                pass
            except Exception as e:
                logging.error(f"Failed to emergency stop: {e}")

        return True

    def set_speed(self, speed_percent):
        """
        设置运动速度

        Args:
            speed_percent: 速度百分比 (0-100)
        """
        speed_percent = max(0, min(100, speed_percent))
        logging.info(f"Setting speed to {speed_percent}%")

        # TODO: 实现速度设置
        pass

    def shutdown(self):
        """关闭控制器"""
        logging.info("Shutting down DOFBOT interface")

        # 回到初始位置
        self.home_position()

        # 松开夹爪
        self.open_gripper()

        if not self.simulation_mode and self.arm:
            try:
                # 关闭连接
                # self.arm.Arm_serial_close()
                pass
            except Exception as e:
                logging.error(f"Failed to shutdown: {e}")


if __name__ == '__main__':
    """测试代码"""
    rospy.init_node('dofbot_interface_test')

    # 创建控制器(仿真模式)
    controller = DOFBOTInterface(simulation_mode=True)

    # 测试关节运动
    print("\nTest 1: Joint motion")
    angles = [10, 20, 30, 40, 50, 0]
    success = controller.move_joints(angles)
    print(f"Move joints: {'Success' if success else 'Failed'}")

    # 测试夹爪
    print("\nTest 2: Gripper control")
    controller.open_gripper()
    time.sleep(1)
    controller.close_gripper(force=50)

    # 测试抓取和放置
    print("\nTest 3: Pick and place")
    pick_pos = (100, 50, 10)
    place_pos = (150, 80, 10)

    if controller.pick(*pick_pos):
        print("Pick successful")
        if controller.place(*place_pos):
            print("Place successful")

    # 回到初始位置
    print("\nTest 4: Home position")
    controller.home_position()

    print("\nTest completed")
