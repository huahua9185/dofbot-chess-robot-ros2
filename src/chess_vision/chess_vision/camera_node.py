#!/usr/bin/env python3
"""
摄像头ROS 2节点
采集图像并发布到ROS话题
"""

import rclpy
from rclpy.node import Node
import cv2
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
from std_msgs.msg import String


class CameraNode(Node):
    """摄像头节点"""

    def __init__(self):
        """初始化摄像头节点"""
        super().__init__('camera_node')

        # 声明参数
        self.declare_parameter('camera_device', 0)
        self.declare_parameter('frame_rate', 30)
        self.declare_parameter('image_width', 640)
        self.declare_parameter('image_height', 480)

        # 获取参数
        self.camera_device = self.get_parameter('camera_device').value
        self.frame_rate = self.get_parameter('frame_rate').value
        self.image_width = self.get_parameter('image_width').value
        self.image_height = self.get_parameter('image_height').value

        # CV Bridge
        self.bridge = CvBridge()

        # 打开摄像头
        self.cap = cv2.VideoCapture(self.camera_device)

        if not self.cap.isOpened():
            self.get_logger().error(f'Failed to open camera device: {self.camera_device}')
            raise RuntimeError("Camera initialization failed")

        # 设置摄像头参数
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.image_width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.image_height)
        self.cap.set(cv2.CAP_PROP_FPS, self.frame_rate)

        # 获取实际参数
        actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = self.cap.get(cv2.CAP_PROP_FPS)

        self.get_logger().info(f'Camera opened: {self.camera_device}')
        self.get_logger().info(f'Resolution: {actual_width}x{actual_height}')
        self.get_logger().info(f'FPS: {actual_fps}')

        # 发布者
        self.image_pub = self.create_publisher(Image, '/camera/image_raw', 10)
        self.status_pub = self.create_publisher(String, '/camera/status', 10)

        # 帧计数
        self.frame_count = 0

        # 创建定时器
        timer_period = 1.0 / self.frame_rate  # 秒
        self.timer = self.create_timer(timer_period, self.publish_frame)

        self.get_logger().info('Camera node ready')

    def publish_frame(self):
        """采集并发布一帧图像"""
        ret, frame = self.cap.read()

        if not ret:
            self.get_logger().warning('Failed to capture frame')
            return

        try:
            # 转换为ROS消息
            image_msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
            image_msg.header.stamp = self.get_clock().now().to_msg()
            image_msg.header.frame_id = 'camera_link'

            # 发布
            self.image_pub.publish(image_msg)

            self.frame_count += 1

            # 每100帧输出一次状态
            if self.frame_count % 100 == 0:
                status_msg = String()
                status_msg.data = f"Camera running, frame count: {self.frame_count}"
                self.status_pub.publish(status_msg)
                self.get_logger().debug(status_msg.data)

        except CvBridgeError as e:
            self.get_logger().error(f'CV Bridge error: {e}')

    def shutdown(self):
        """关闭摄像头"""
        self.get_logger().info('Shutting down camera node')

        if self.cap.isOpened():
            self.cap.release()
            self.get_logger().info('Camera released')

    def __del__(self):
        """析构函数"""
        self.shutdown()


def main(args=None):
    """主函数"""
    rclpy.init(args=args)

    try:
        node = CameraNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f'Error: {e}')
    finally:
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
