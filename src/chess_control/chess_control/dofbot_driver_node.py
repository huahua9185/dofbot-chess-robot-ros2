#!/usr/bin/env python3
"""
DOFBOT驱动ROS 2节点
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32MultiArray


class DOFBOTDriverNode(Node):
    """DOFBOT驱动节点"""

    def __init__(self):
        super().__init__('dofbot_driver_node')

        # 声明参数
        self.declare_parameter('simulation_mode', False)
        self.simulation_mode = self.get_parameter('simulation_mode').value

        # 发布者
        self.joint_state_pub = self.create_publisher(JointState, '/dofbot/joint_states', 10)

        # 订阅者
        self.joint_cmd_sub = self.create_subscription(
            Float32MultiArray,
            '/dofbot/joint_command',
            self.joint_cmd_callback,
            10
        )
        self.gripper_cmd_sub = self.create_subscription(
            Float32MultiArray,
            '/dofbot/gripper_command',
            self.gripper_cmd_callback,
            10
        )

        # 定时器
        self.timer = self.create_timer(0.1, self.publish_joint_states)

        self.get_logger().info(f'DOFBOT driver node ready (sim={self.simulation_mode})')

    def joint_cmd_callback(self, msg):
        """处理关节命令"""
        self.get_logger().debug(f'Received joint command: {msg.data}')

    def gripper_cmd_callback(self, msg):
        """处理夹爪命令"""
        self.get_logger().debug(f'Received gripper command: {msg.data}')

    def publish_joint_states(self):
        """发布关节状态"""
        joint_state = JointState()
        joint_state.header.stamp = self.get_clock().now().to_msg()
        joint_state.name = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6']
        joint_state.position = [0.0] * 6
        self.joint_state_pub.publish(joint_state)


def main(args=None):
    rclpy.init(args=args)
    node = DOFBOTDriverNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
