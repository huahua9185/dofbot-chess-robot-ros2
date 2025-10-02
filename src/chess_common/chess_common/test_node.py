#!/usr/bin/env python3
"""
ROS 2 测试节点 - 演示coordinate_transformer和消息发布
"""

import rclpy
from rclpy.node import Node
from chess_msgs.msg import ChessMove, BoardState
from std_msgs.msg import Header
from .coordinate_transformer import CoordinateTransformer


class ChessTestNode(Node):
    """测试节点"""

    def __init__(self):
        super().__init__('chess_test_node')

        # 创建发布者
        self.move_publisher = self.create_publisher(
            ChessMove,
            '/chess/test_move',
            10
        )

        self.board_publisher = self.create_publisher(
            BoardState,
            '/chess/test_board',
            10
        )

        # 创建坐标转换器
        self.transformer = CoordinateTransformer(node=self)

        # 创建定时器 - 每2秒发布一次
        self.timer = self.create_timer(2.0, self.timer_callback)

        self.get_logger().info('Chess Test Node started')
        self.count = 0

    def timer_callback(self):
        """定时器回调 - 测试坐标转换和消息发布"""
        self.count += 1

        # 测试坐标转换
        test_squares = ['e2', 'e4', 'd2', 'd4', 'g1', 'f3']
        square_idx = self.count % len(test_squares)
        square = test_squares[square_idx]

        world_pos = self.transformer.chess_square_to_world(square)

        if world_pos:
            self.get_logger().info(
                f'坐标转换测试: {square} -> ({world_pos[0]:.1f}, {world_pos[1]:.1f}, {world_pos[2]:.1f}) mm'
            )

        # 发布测试走法消息
        move_msg = ChessMove()
        move_msg.header = Header()
        move_msg.header.stamp = self.get_clock().now().to_msg()
        move_msg.header.frame_id = 'world'

        # 模拟e2到e4的移动
        move_msg.from_square = 'e2'
        move_msg.to_square = 'e4'
        move_msg.promotion = ''
        move_msg.is_capture = False
        move_msg.is_castling = False
        move_msg.is_en_passant = False
        move_msg.uci = 'e2e4'

        self.move_publisher.publish(move_msg)
        self.get_logger().info(f'发布走法: {move_msg.uci}')

        # 发布测试棋盘状态
        board_msg = BoardState()
        board_msg.header = Header()
        board_msg.header.stamp = self.get_clock().now().to_msg()
        board_msg.header.frame_id = 'world'

        # 初始FEN
        board_msg.fen = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
        board_msg.white_to_move = True
        board_msg.halfmove_clock = 0
        board_msg.fullmove_number = 1

        self.board_publisher.publish(board_msg)
        self.get_logger().info(f'发布棋盘状态 (回合 #{self.count})')


def main(args=None):
    rclpy.init(args=args)

    node = ChessTestNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
