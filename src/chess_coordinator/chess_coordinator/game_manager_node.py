#!/usr/bin/env python3
"""
游戏管理器ROS 2节点
"""

import rclpy
from rclpy.node import Node
from chess_msgs.msg import BoardState, ChessMove
from chess_msgs.srv import CalculateMove, GetBoardState
from std_msgs.msg import String
import chess


class GameManagerNode(Node):
    """游戏管理器节点"""

    def __init__(self):
        super().__init__('game_manager_node')

        # 声明参数
        self.declare_parameter('human_color', 'white')
        self.declare_parameter('auto_start', False)

        human_color_str = self.get_parameter('human_color').value
        self.auto_start = self.get_parameter('auto_start').value

        # 棋盘
        self.board = chess.Board()
        self.human_color = chess.WHITE if human_color_str == 'white' else chess.BLACK

        # 订阅者
        self.board_state_sub = self.create_subscription(
            BoardState,
            '/chess/board_state',
            self.board_state_callback,
            10
        )

        # 发布者
        self.status_pub = self.create_publisher(String, '/chess/game_status', 10)
        self.ai_move_req_pub = self.create_publisher(String, '/chess/ai_move_request', 10)

        # 服务客户端
        self.calculate_move_client = self.create_client(CalculateMove, '/chess/calculate_move')

        self.get_logger().info(f'Game manager node ready (human: {human_color_str})')

    def board_state_callback(self, msg):
        """处理棋盘状态更新"""
        self.get_logger().debug(f'Received board state: {msg.fen}')
        try:
            self.board = chess.Board(msg.fen)
        except Exception as e:
            self.get_logger().error(f'Failed to parse FEN: {e}')


def main(args=None):
    rclpy.init(args=args)
    node = GameManagerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
