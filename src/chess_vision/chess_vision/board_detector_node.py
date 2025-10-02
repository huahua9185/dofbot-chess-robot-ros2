#!/usr/bin/env python3
"""
棋盘检测ROS 2节点
订阅摄像头图像,检测棋盘并发布透视变换后的图像
"""

import rclpy
from rclpy.node import Node
import cv2
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
from .board_detector import ChessBoardDetector


class BoardDetectorNode(Node):
    """棋盘检测节点"""

    def __init__(self):
        """初始化棋盘检测节点"""
        super().__init__('board_detector_node')

        # 声明参数
        self.declare_parameter('detection_method', 'aruco')  # 'aruco' 或 'edge'
        self.declare_parameter('debug', False)

        # 获取参数
        detection_method = self.get_parameter('detection_method').value
        self.debug = self.get_parameter('debug').value

        # CV Bridge
        self.bridge = CvBridge()

        # 创建检测器
        self.detector = ChessBoardDetector(method=detection_method)

        # 订阅者
        self.image_sub = self.create_subscription(
            Image,
            '/camera/image_raw',
            self.image_callback,
            10
        )

        # 发布者
        self.board_image_pub = self.create_publisher(Image, '/chess/board_image', 10)
        self.debug_image_pub = self.create_publisher(Image, '/chess/debug_image', 10) if self.debug else None

        self.get_logger().info(f'Board detector node ready (method: {detection_method})')

    def image_callback(self, msg):
        """处理图像消息"""
        try:
            # 转换为OpenCV格式
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

            # 检测棋盘
            warped, corners, success = self.detector.detect_board(cv_image)

            if not success:
                self.get_logger().warning('Failed to detect chess board')
                return

            # 发布透视变换后的棋盘图像
            warped_msg = self.bridge.cv2_to_imgmsg(warped, encoding='bgr8')
            warped_msg.header = msg.header
            self.board_image_pub.publish(warped_msg)

            # 调试模式:发布带有角点标记的图像
            if self.debug and corners is not None and self.debug_image_pub:
                debug_image = cv_image.copy()
                for corner in corners:
                    cv2.circle(debug_image, tuple(corner.astype(int)), 10, (0, 255, 0), -1)
                debug_msg = self.bridge.cv2_to_imgmsg(debug_image, encoding='bgr8')
                debug_msg.header = msg.header
                self.debug_image_pub.publish(debug_msg)

        except CvBridgeError as e:
            self.get_logger().error(f'CV Bridge error: {e}')
        except Exception as e:
            self.get_logger().error(f'Detection error: {e}')


def main(args=None):
    """主函数"""
    rclpy.init(args=args)

    try:
        node = BoardDetectorNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
