#!/usr/bin/env python3
"""
DOFBOT运动学求解器
提供正运动学(FK)和逆运动学(IK)功能

注意: 这是一个简化的实现,实际的DOFBOT运动学参数需要根据
     官方文档或实测数据进行调整
"""

import numpy as np
import math


class DOFBOTKinematics:
    """DOFBOT 6自由度机械臂运动学"""

    def __init__(self):
        """初始化运动学参数"""
        # DH参数 (需要根据实际DOFBOT-Pro参数调整)
        # [a, alpha, d, theta_offset]
        self.dh_params = [
            [0,      np.pi/2,  61.0,  0],      # Joint 1
            [105.0,  0,        0,     -np.pi/2],  # Joint 2
            [95.0,   0,        0,     0],      # Joint 3
            [0,      np.pi/2,  0,     0],      # Joint 4
            [0,      -np.pi/2, 0,     0],      # Joint 5
            [0,      0,        60.0,  0],      # Joint 6 (gripper)
        ]

        # 关节限位(弧度)
        self.joint_limits = [
            (-np.pi/2, np.pi/2),   # Joint 1
            (-np.pi/2, np.pi/2),   # Joint 2
            (-np.pi/2, np.pi/2),   # Joint 3
            (-np.pi/2, np.pi/2),   # Joint 4
            (-np.pi/2, np.pi/2),   # Joint 5
            (-np.pi, np.pi),       # Joint 6
        ]

    def dh_matrix(self, a, alpha, d, theta):
        """
        计算DH变换矩阵

        Args:
            a: link length
            alpha: link twist
            d: link offset
            theta: joint angle

        Returns:
            4x4 transformation matrix
        """
        ct = np.cos(theta)
        st = np.sin(theta)
        ca = np.cos(alpha)
        sa = np.sin(alpha)

        return np.array([
            [ct, -st*ca,  st*sa, a*ct],
            [st,  ct*ca, -ct*sa, a*st],
            [0,   sa,     ca,    d],
            [0,   0,      0,     1]
        ])

    def forward_kinematics(self, joint_angles):
        """
        正运动学: 关节角度 -> 末端位姿

        Args:
            joint_angles: list of 6 joint angles (radians)

        Returns:
            tuple: (position, rotation_matrix)
                - position: [x, y, z] in mm
                - rotation_matrix: 3x3 rotation matrix
        """
        if len(joint_angles) != 6:
            raise ValueError("Expected 6 joint angles")

        # 初始化变换矩阵为单位矩阵
        T = np.eye(4)

        # 累积变换
        for i in range(6):
            a, alpha, d, theta_offset = self.dh_params[i]
            theta = joint_angles[i] + theta_offset

            Ti = self.dh_matrix(a, alpha, d, theta)
            T = np.dot(T, Ti)

        # 提取位置和旋转
        position = T[0:3, 3]
        rotation = T[0:3, 0:3]

        return position, rotation

    def inverse_kinematics(self, target_pos, target_orientation=None):
        """
        逆运动学: 末端位姿 -> 关节角度

        这是一个简化的解析解实现,适用于特定配置
        实际应该使用数值方法或专用库(如IKFast, KDL等)

        Args:
            target_pos: [x, y, z] target position in mm
            target_orientation: [pitch, roll, yaw] in radians (optional)

        Returns:
            list of 6 joint angles (radians) or None if no solution
        """
        x, y, z = target_pos

        # 简化的几何解法(仅适用于特定姿态)
        # 这里提供一个基础框架,实际需要完整的解析解

        # Joint 1: 基座旋转
        theta1 = np.arctan2(y, x)

        # 计算平面距离
        r = np.sqrt(x**2 + y**2)

        # 考虑末端执行器长度
        end_effector_length = self.dh_params[5][2]  # d6
        z_target = z - self.dh_params[0][2]  # 减去基座高度

        # Joint 2 和 Joint 3: 二连杆平面IK
        L1 = self.dh_params[1][0]  # a2
        L2 = self.dh_params[2][0]  # a3

        # 目标点到肩部的距离
        d = np.sqrt(r**2 + z_target**2)

        # 检查是否在工作空间内
        if d > (L1 + L2) or d < abs(L1 - L2):
            return None  # 无解

        # 余弦定理求Joint 3
        cos_theta3 = (d**2 - L1**2 - L2**2) / (2 * L1 * L2)
        cos_theta3 = np.clip(cos_theta3, -1.0, 1.0)
        theta3 = np.arccos(cos_theta3)

        # Joint 2
        alpha = np.arctan2(z_target, r)
        beta = np.arctan2(L2 * np.sin(theta3), L1 + L2 * np.cos(theta3))
        theta2 = alpha - beta

        # Joint 4, 5, 6: 腕部关节(简化处理)
        if target_orientation:
            pitch, roll, yaw = target_orientation
            theta4 = 0
            theta5 = pitch
            theta6 = yaw
        else:
            # 保持末端执行器竖直向下
            theta4 = 0
            theta5 = -(theta2 + theta3)
            theta6 = 0

        joint_angles = [theta1, theta2, theta3, theta4, theta5, theta6]

        # 检查关节限位
        for i, angle in enumerate(joint_angles):
            min_limit, max_limit = self.joint_limits[i]
            if angle < min_limit or angle > max_limit:
                return None  # 超出限位

        return joint_angles

    def jacobian(self, joint_angles):
        """
        计算雅可比矩阵

        Args:
            joint_angles: list of 6 joint angles (radians)

        Returns:
            6x6 Jacobian matrix
        """
        # 数值微分计算雅可比
        epsilon = 1e-6
        J = np.zeros((6, 6))

        # 当前位姿
        pos0, rot0 = self.forward_kinematics(joint_angles)

        for i in range(6):
            # 扰动第i个关节
            angles_plus = joint_angles.copy()
            angles_plus[i] += epsilon

            pos_plus, rot_plus = self.forward_kinematics(angles_plus)

            # 位置导数
            J[0:3, i] = (pos_plus - pos0) / epsilon

            # 姿态导数(简化处理)
            # TODO: 完整的姿态导数计算

        return J

    def check_workspace(self, position):
        """
        检查目标位置是否在工作空间内

        Args:
            position: [x, y, z] position in mm

        Returns:
            bool: True if in workspace
        """
        x, y, z = position

        # 计算距离基座的距离
        r = np.sqrt(x**2 + y**2)

        # 简单的球形工作空间检查
        max_reach = sum([self.dh_params[i][0] for i in range(1, 4)])
        min_reach = 50  # 最小半径

        distance = np.sqrt(r**2 + z**2)

        return min_reach <= distance <= max_reach


class SimpleIKSolver:
    """
    简化的IK求解器
    使用数值优化方法求解IK
    """

    def __init__(self, kinematics):
        """
        Args:
            kinematics: DOFBOTKinematics instance
        """
        self.kin = kinematics

    def solve(self, target_pos, initial_guess=None, max_iterations=100, tolerance=1e-3):
        """
        使用雅可比伪逆法求解IK

        Args:
            target_pos: [x, y, z] target position
            initial_guess: initial joint angles (optional)
            max_iterations: maximum iterations
            tolerance: position error tolerance

        Returns:
            list of joint angles or None
        """
        if initial_guess is None:
            # 默认初始位置
            joint_angles = [0.0] * 6
        else:
            joint_angles = list(initial_guess)

        for iteration in range(max_iterations):
            # 正运动学
            current_pos, _ = self.kin.forward_kinematics(joint_angles)

            # 计算误差
            error = np.array(target_pos) - current_pos
            error_norm = np.linalg.norm(error)

            if error_norm < tolerance:
                return joint_angles  # 收敛

            # 计算雅可比
            J = self.kin.jacobian(joint_angles)
            J_pos = J[0:3, :]  # 仅位置部分

            # 伪逆
            J_pinv = np.linalg.pinv(J_pos)

            # 更新关节角度
            delta_theta = np.dot(J_pinv, error)
            joint_angles = [joint_angles[i] + delta_theta[i] for i in range(6)]

            # 检查限位
            for i in range(6):
                min_limit, max_limit = self.kin.joint_limits[i]
                joint_angles[i] = np.clip(joint_angles[i], min_limit, max_limit)

        # 未收敛
        return None


if __name__ == '__main__':
    """测试代码"""
    kin = DOFBOTKinematics()

    print("=== DOFBOT Kinematics Test ===\n")

    # 测试正运动学
    print("Test 1: Forward Kinematics")
    joint_angles = [0, 0, 0, 0, 0, 0]
    pos, rot = kin.forward_kinematics(joint_angles)
    print(f"Joint angles: {[math.degrees(a) for a in joint_angles]}")
    print(f"End effector position: {pos}")
    print(f"Rotation matrix:\n{rot}\n")

    # 测试逆运动学
    print("Test 2: Inverse Kinematics")
    target_pos = [150, 0, 100]  # mm
    solution = kin.inverse_kinematics(target_pos)

    if solution:
        print(f"Target position: {target_pos}")
        print(f"Joint solution: {[math.degrees(a) for a in solution]}")

        # 验证
        pos_verify, _ = kin.forward_kinematics(solution)
        print(f"Verification position: {pos_verify}")
        error = np.linalg.norm(np.array(target_pos) - pos_verify)
        print(f"Position error: {error:.4f} mm\n")
    else:
        print("No IK solution found\n")

    # 测试工作空间
    print("Test 3: Workspace Check")
    test_positions = [
        [200, 0, 100],
        [100, 100, 50],
        [500, 0, 0],  # 超出范围
    ]

    for pos in test_positions:
        in_workspace = kin.check_workspace(pos)
        print(f"Position {pos}: {'IN' if in_workspace else 'OUT OF'} workspace")
