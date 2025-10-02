#!/usr/bin/env python3
"""
机械臂控制ROS 2节点
"""

import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer
from chess_msgs.msg import ChessMove
from chess_msgs.action import PickAndPlace
from std_msgs.msg import Float32MultiArray


class ArmControllerNode(Node):
    """机械臂控制节点"""

    def __init__(self):
        super().__init__('arm_controller_node')

        # 声明参数
        self.declare_parameter('simulation_mode', False)
        self.simulation_mode = self.get_parameter('simulation_mode').value

        # Action服务器
        self._action_server = ActionServer(
            self,
            PickAndPlace,
            '/dofbot/pick_and_place',
            self.execute_pick_place
        )

        # 订阅者
        self.move_sub = self.create_subscription(
            ChessMove,
            '/chess/ai_move',
            self.move_callback,
            10
        )

        # 发布者
        self.joint_cmd_pub = self.create_publisher(Float32MultiArray, '/dofbot/joint_command', 10)
        self.gripper_cmd_pub = self.create_publisher(Float32MultiArray, '/dofbot/gripper_command', 10)

        self.get_logger().info(f'Arm controller node ready (sim={self.simulation_mode})')

    def move_callback(self, msg):
        """处理AI走法"""
        self.get_logger().info(f'Received move: {msg.uci}')

    async def execute_pick_place(self, goal_handle):
        """执行抓取放置action"""
        self.get_logger().info('Executing pick and place...')

        feedback_msg = PickAndPlace.Feedback()
        feedback_msg.current_stage = 'completed'
        feedback_msg.progress = 1.0
        goal_handle.publish_feedback(feedback_msg)

        goal_handle.succeed()

        result = PickAndPlace.Result()
        result.success = True
        result.message = 'Simulated pick and place completed'
        result.execution_time = 0.0
        return result


def main(args=None):
    rclpy.init(args=args)
    node = ArmControllerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
