#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
标定工具 - 相机内参标定和手眼标定
支持棋盘格标定板和ArUco标记板
"""

import rospy
import cv2
import numpy as np
import yaml
import os
import sys
from pathlib import Path
import argparse
from datetime import datetime
import tf2_ros
import geometry_msgs.msg
from sensor_msgs.msg import Image, JointState
from cv_bridge import CvBridge
import tf.transformations as tft

class CameraCalibration:
    """相机内参标定"""

    def __init__(self, board_size=(9, 6), square_size=25.0):
        """
        Args:
            board_size: 棋盘格内角点数量 (width, height)
            square_size: 棋盘格边长(mm)
        """
        self.board_size = board_size
        self.square_size = square_size

        # 准备棋盘格角点的世界坐标
        self.objp = np.zeros((board_size[0] * board_size[1], 3), np.float32)
        self.objp[:, :2] = np.mgrid[0:board_size[0], 0:board_size[1]].T.reshape(-1, 2)
        self.objp *= square_size

        self.obj_points = []  # 3D点
        self.img_points = []  # 2D点
        self.images = []

        print(f"📐 相机标定初始化: 棋盘格尺寸={board_size}, 格子边长={square_size}mm")

    def capture_images(self, device_id=0, num_images=20):
        """采集标定图像"""
        cap = cv2.VideoCapture(device_id)
        if not cap.isOpened():
            print(f"❌ 无法打开摄像头 {device_id}")
            return False

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        print(f"\n📷 开始采集标定图像 (目标: {num_images}张)")
        print("   - 按空格键捕获图像")
        print("   - 按ESC键退出")
        print("   - 将棋盘格放在不同位置和角度\n")

        captured = 0

        while captured < num_images:
            ret, frame = cap.read()
            if not ret:
                break

            # 检测角点
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            ret_corners, corners = cv2.findChessboardCorners(
                gray, self.board_size,
                cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
            )

            # 显示
            display = frame.copy()
            if ret_corners:
                cv2.drawChessboardCorners(display, self.board_size, corners, ret_corners)
                cv2.putText(display, "Chessboard Detected! Press SPACE to capture",
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            else:
                cv2.putText(display, "No chessboard detected",
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            cv2.putText(display, f"Captured: {captured}/{num_images}",
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.imshow("Camera Calibration", display)

            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break
            elif key == 32 and ret_corners:  # SPACE
                # 精细化角点
                criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
                corners_refined = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)

                self.obj_points.append(self.objp)
                self.img_points.append(corners_refined)
                self.images.append(frame.copy())
                captured += 1
                print(f"✅ 已捕获 {captured}/{num_images}")

        cap.release()
        cv2.destroyAllWindows()

        if captured < 10:
            print(f"❌ 捕获的图像太少 ({captured}张), 至少需要10张")
            return False

        print(f"✅ 成功捕获 {captured} 张标定图像")
        return True

    def calibrate(self):
        """执行标定"""
        if len(self.img_points) < 10:
            print("❌ 标定图像不足")
            return None

        print("\n🔄 正在标定...")

        img_size = (self.images[0].shape[1], self.images[0].shape[0])

        ret, camera_matrix, dist_coeffs, rvecs, tvecs = cv2.calibrateCamera(
            self.obj_points, self.img_points, img_size, None, None
        )

        if not ret:
            print("❌ 标定失败")
            return None

        # 计算重投影误差
        total_error = 0
        for i in range(len(self.obj_points)):
            img_points2, _ = cv2.projectPoints(
                self.obj_points[i], rvecs[i], tvecs[i],
                camera_matrix, dist_coeffs
            )
            error = cv2.norm(self.img_points[i], img_points2, cv2.NORM_L2) / len(img_points2)
            total_error += error

        mean_error = total_error / len(self.obj_points)

        print(f"✅ 标定完成!")
        print(f"   - 重投影误差: {mean_error:.3f} 像素")
        print(f"   - 焦距fx: {camera_matrix[0, 0]:.2f}")
        print(f"   - 焦距fy: {camera_matrix[1, 1]:.2f}")
        print(f"   - 主点cx: {camera_matrix[0, 2]:.2f}")
        print(f"   - 主点cy: {camera_matrix[1, 2]:.2f}")

        return {
            'camera_matrix': camera_matrix,
            'dist_coeffs': dist_coeffs,
            'img_size': img_size,
            'reprojection_error': mean_error
        }

    def save_calibration(self, result, output_file):
        """保存标定结果"""
        data = {
            'camera_matrix': {
                'rows': 3,
                'cols': 3,
                'data': result['camera_matrix'].flatten().tolist()
            },
            'distortion_coefficients': {
                'rows': 1,
                'cols': 5,
                'data': result['dist_coeffs'].flatten().tolist()
            },
            'image_width': result['img_size'][0],
            'image_height': result['img_size'][1],
            'reprojection_error': float(result['reprojection_error']),
            'calibration_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        with open(output_file, 'w') as f:
            yaml.dump(data, f, default_flow_style=False)

        print(f"💾 标定结果已保存到: {output_file}")


class HandEyeCalibration:
    """手眼标定 - Eye-to-Hand配置"""

    def __init__(self, camera_matrix, dist_coeffs, marker_size=50.0):
        """
        Args:
            camera_matrix: 相机内参矩阵
            dist_coeffs: 畸变系数
            marker_size: ArUco标记边长(mm)
        """
        self.camera_matrix = camera_matrix
        self.dist_coeffs = dist_coeffs
        self.marker_size = marker_size

        self.aruco_dict = cv2.aruco.Dictionary_get(cv2.aruco.DICT_4X4_50)
        self.aruco_params = cv2.aruco.DetectorParameters_create()

        self.robot_poses = []  # 机械臂末端位姿
        self.camera_poses = []  # 相机观测到的标记位姿

        self.bridge = CvBridge()
        self.joint_state = None

        print(f"🤖 手眼标定初始化: ArUco标记尺寸={marker_size}mm")

    def joint_state_callback(self, msg):
        """接收机械臂关节状态"""
        self.joint_state = msg

    def capture_poses(self, device_id=0, num_poses=15):
        """采集手眼标定位姿对"""
        # 订阅机械臂状态
        rospy.init_node('hand_eye_calibration', anonymous=True)
        rospy.Subscriber('/dofbot/joint_states', JointState, self.joint_state_callback)

        # 等待关节状态
        print("\n⏳ 等待机械臂状态...")
        rospy.sleep(1.0)

        if self.joint_state is None:
            print("❌ 无法获取机械臂状态, 请确保机械臂节点已启动")
            return False

        cap = cv2.VideoCapture(device_id)
        if not cap.isOpened():
            print(f"❌ 无法打开摄像头 {device_id}")
            return False

        print(f"\n📷 开始采集手眼标定位姿对 (目标: {num_poses}组)")
        print("   - 将ArUco标记固定在工作空间")
        print("   - 移动机械臂到不同位置和角度")
        print("   - 按空格键捕获当前位姿")
        print("   - 按ESC键退出\n")

        captured = 0

        # 从配置加载运动学参数
        from chess_control.src.kinematics import DOFBOTKinematics
        kinematics = DOFBOTKinematics()

        while captured < num_poses:
            ret, frame = cap.read()
            if not ret:
                break

            # 检测ArUco标记
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            corners, ids, rejected = cv2.aruco.detectMarkers(
                gray, self.aruco_dict, parameters=self.aruco_params
            )

            display = frame.copy()
            marker_detected = False
            rvec, tvec = None, None

            if ids is not None and len(ids) > 0:
                # 绘制检测到的标记
                cv2.aruco.drawDetectedMarkers(display, corners, ids)

                # 估计位姿
                rvecs, tvecs, _ = cv2.aruco.estimatePoseSingleMarkers(
                    corners, self.marker_size, self.camera_matrix, self.dist_coeffs
                )

                # 只使用第一个标记
                rvec, tvec = rvecs[0], tvecs[0]
                cv2.aruco.drawAxis(display, self.camera_matrix, self.dist_coeffs,
                                  rvec, tvec, self.marker_size * 0.5)

                marker_detected = True
                cv2.putText(display, "Marker Detected! Press SPACE to capture",
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            else:
                cv2.putText(display, "No marker detected",
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            cv2.putText(display, f"Captured: {captured}/{num_poses}",
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.imshow("Hand-Eye Calibration", display)

            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break
            elif key == 32 and marker_detected:  # SPACE
                # 获取机械臂末端位姿
                joint_angles = list(self.joint_state.position)[:6]
                end_effector_pos, end_effector_rot = kinematics.forward_kinematics(joint_angles)

                # 相机观测到的标记位姿
                R_cam, _ = cv2.Rodrigues(rvec)
                T_cam = tvec.flatten()

                # 保存位姿对
                self.robot_poses.append((end_effector_pos, end_effector_rot))
                self.camera_poses.append((R_cam, T_cam))

                captured += 1
                print(f"✅ 已捕获位姿对 {captured}/{num_poses}")
                print(f"   末端位置: [{end_effector_pos[0]:.1f}, {end_effector_pos[1]:.1f}, {end_effector_pos[2]:.1f}]")

        cap.release()
        cv2.destroyAllWindows()

        if captured < 5:
            print(f"❌ 捕获的位姿对太少 ({captured}组), 至少需要5组")
            return False

        print(f"✅ 成功捕获 {captured} 组位姿对")
        return True

    def calibrate(self):
        """执行手眼标定"""
        if len(self.robot_poses) < 5:
            print("❌ 位姿对不足")
            return None

        print("\n🔄 正在执行手眼标定...")

        # 准备数据
        R_gripper2base = []
        t_gripper2base = []
        R_target2cam = []
        t_target2cam = []

        for (pos, rot), (R_cam, T_cam) in zip(self.robot_poses, self.camera_poses):
            # 机械臂末端到基座的变换
            R_gripper2base.append(rot)
            t_gripper2base.append(pos.reshape(3, 1))

            # 标记到相机的变换
            R_target2cam.append(R_cam)
            t_target2cam.append(T_cam.reshape(3, 1))

        # 使用OpenCV手眼标定
        # Eye-to-Hand: 相机固定在外部, 标记在机械臂末端
        # 这里我们假设相机固定, 标记固定在工作空间
        # 实际计算的是 base_to_camera 变换

        R_cam2gripper, t_cam2gripper = cv2.calibrateHandEye(
            R_gripper2base, t_gripper2base,
            R_target2cam, t_target2cam,
            method=cv2.CALIB_HAND_EYE_TSAI
        )

        # 计算标定误差
        errors = []
        for i in range(len(self.robot_poses)):
            R_g2b = R_gripper2base[i]
            t_g2b = t_gripper2base[i]
            R_t2c = R_target2cam[i]
            t_t2c = t_target2cam[i]

            # 重投影: R_t2c_estimated = R_cam2gripper @ R_g2b @ R_base2target
            # 这里简化为检查整体一致性
            R_estimated = R_cam2gripper @ R_g2b
            t_estimated = R_cam2gripper @ t_g2b + t_cam2gripper

            R_error = np.linalg.norm(cv2.Rodrigues(R_t2c)[0] - cv2.Rodrigues(R_estimated)[0])
            t_error = np.linalg.norm(t_t2c - t_estimated)
            errors.append((R_error, t_error))

        mean_R_error = np.mean([e[0] for e in errors])
        mean_t_error = np.mean([e[1] for e in errors])

        print(f"✅ 手眼标定完成!")
        print(f"   - 旋转误差: {mean_R_error:.3f} rad")
        print(f"   - 平移误差: {mean_t_error:.3f} mm")

        # 转换为四元数
        quat = tft.quaternion_from_matrix(np.vstack([
            np.hstack([R_cam2gripper, t_cam2gripper]),
            [0, 0, 0, 1]
        ]))

        return {
            'rotation_matrix': R_cam2gripper,
            'translation': t_cam2gripper.flatten(),
            'quaternion': quat,
            'rotation_error': mean_R_error,
            'translation_error': mean_t_error
        }

    def save_calibration(self, result, output_file):
        """保存手眼标定结果"""
        # 读取现有配置
        if os.path.exists(output_file):
            with open(output_file, 'r') as f:
                data = yaml.safe_load(f) or {}
        else:
            data = {}

        # 添加手眼标定结果
        data['hand_eye_calibration'] = {
            'camera_to_base': {
                'translation': result['translation'].tolist(),
                'rotation_matrix': result['rotation_matrix'].tolist(),
                'quaternion': result['quaternion'].tolist()
            },
            'rotation_error': float(result['rotation_error']),
            'translation_error': float(result['translation_error']),
            'calibration_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        with open(output_file, 'w') as f:
            yaml.dump(data, f, default_flow_style=False)

        print(f"💾 手眼标定结果已保存到: {output_file}")


def main():
    parser = argparse.ArgumentParser(description='相机和手眼标定工具')
    parser.add_argument('--mode', type=str, choices=['camera', 'hand-eye', 'both'],
                       default='both', help='标定模式')
    parser.add_argument('--camera-id', type=int, default=0, help='摄像头设备ID')
    parser.add_argument('--board-width', type=int, default=9, help='棋盘格内角点宽度')
    parser.add_argument('--board-height', type=int, default=6, help='棋盘格内角点高度')
    parser.add_argument('--square-size', type=float, default=25.0, help='棋盘格边长(mm)')
    parser.add_argument('--marker-size', type=float, default=50.0, help='ArUco标记边长(mm)')
    parser.add_argument('--camera-images', type=int, default=20, help='相机标定图像数量')
    parser.add_argument('--hand-eye-poses', type=int, default=15, help='手眼标定位姿对数量')
    parser.add_argument('--output-camera', type=str,
                       default='../config/camera_calibration.yaml',
                       help='相机标定结果输出文件')
    parser.add_argument('--output-hand-eye', type=str,
                       default='../config/hand_eye_calibration.yaml',
                       help='手眼标定结果输出文件')

    args = parser.parse_args()

    # 确保输出目录存在
    os.makedirs(os.path.dirname(args.output_camera), exist_ok=True)
    os.makedirs(os.path.dirname(args.output_hand_eye), exist_ok=True)

    print("\n" + "="*60)
    print("  📐 DOFBOT 国际象棋机器人 - 标定工具")
    print("="*60 + "\n")

    # 相机标定
    camera_result = None
    if args.mode in ['camera', 'both']:
        print("\n【第1步】相机内参标定")
        print("-" * 60)

        cam_calib = CameraCalibration(
            board_size=(args.board_width, args.board_height),
            square_size=args.square_size
        )

        if cam_calib.capture_images(args.camera_id, args.camera_images):
            camera_result = cam_calib.calibrate()
            if camera_result:
                cam_calib.save_calibration(camera_result, args.output_camera)

        if camera_result is None:
            print("\n❌ 相机标定失败")
            if args.mode == 'both':
                print("   无法继续手眼标定")
                return 1

    # 手眼标定
    if args.mode in ['hand-eye', 'both']:
        print("\n【第2步】手眼标定")
        print("-" * 60)

        # 如果没有相机标定结果,尝试加载
        if camera_result is None:
            if os.path.exists(args.output_camera):
                print(f"📂 加载相机标定结果: {args.output_camera}")
                with open(args.output_camera, 'r') as f:
                    cam_data = yaml.safe_load(f)

                camera_matrix = np.array(cam_data['camera_matrix']['data']).reshape(3, 3)
                dist_coeffs = np.array(cam_data['distortion_coefficients']['data'])
            else:
                print("❌ 未找到相机标定结果,请先执行相机标定")
                return 1
        else:
            camera_matrix = camera_result['camera_matrix']
            dist_coeffs = camera_result['dist_coeffs']

        hand_eye_calib = HandEyeCalibration(
            camera_matrix, dist_coeffs,
            marker_size=args.marker_size
        )

        if hand_eye_calib.capture_poses(args.camera_id, args.hand_eye_poses):
            hand_eye_result = hand_eye_calib.calibrate()
            if hand_eye_result:
                hand_eye_calib.save_calibration(hand_eye_result, args.output_hand_eye)

    print("\n" + "="*60)
    print("  ✅ 标定完成!")
    print("="*60 + "\n")

    return 0


if __name__ == '__main__':
    sys.exit(main())
