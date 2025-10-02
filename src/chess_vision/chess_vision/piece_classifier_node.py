#!/usr/bin/env python3
"""
棋子分类ROS 2节点
订阅棋盘图像,分类所有格子中的棋子,发布棋盘状态
"""

import rclpy
from rclpy.node import Node
import cv2
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
from chess_msgs.msg import BoardState, PiecePosition
from chess_msgs.srv import GetBoardState
from geometry_msgs.msg import Point
from .board_detector import ChessBoardDetector
from .piece_classifier import ChessPieceClassifier
from .fen_generator import FENGenerator


class PieceClassifierNode(Node):
    """棋子分类节点"""

    def __init__(self):
        """初始化棋子分类节点"""
        super().__init__('piece_classifier_node')

        # 声明参数
        self.declare_parameter('classification_method', 'traditional')  # 'tflite' 或 'traditional'
        self.declare_parameter('model_path', '')
        self.declare_parameter('detection_method', 'aruco')

        # 获取参数
        classification_method = self.get_parameter('classification_method').value
        model_path = self.get_parameter('model_path').value
        detection_method = self.get_parameter('detection_method').value

        # CV Bridge
        self.bridge = CvBridge()

        # 创建检测器和分类器
        self.detector = ChessBoardDetector(method=detection_method)
        self.classifier = ChessPieceClassifier(
            method=classification_method,
            model_path=model_path if model_path else None
        )
        self.fen_generator = FENGenerator()

        # 当前棋盘状态
        self.current_board_state = None

        # 订阅者
        self.image_sub = self.create_subscription(
            Image,
            '/chess/board_image',
            self.image_callback,
            10
        )

        # 发布者
        self.board_state_pub = self.create_publisher(BoardState, '/chess/board_state', 10)

        # 服务
        self.get_state_srv = self.create_service(
            GetBoardState,
            '/chess/get_board_state',
            self.handle_get_board_state
        )

        self.get_logger().info(f'Piece classifier node ready (method: {classification_method})')

    def image_callback(self, msg):
        """处理棋盘图像消息"""
        try:
            # 转换为OpenCV格式
            warped_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

            # 分割格子
            squares = self.detector.split_squares(warped_image)

            if squares is None:
                self.get_logger().warning('Failed to split board into squares')
                return

            # 分类所有格子
            piece_positions = {}
            classification_results = self.classifier.classify_board(squares)

            for square_name, (piece_symbol, confidence) in classification_results.items():
                piece_positions[square_name] = piece_symbol
                self.get_logger().debug(f'{square_name}: {piece_symbol} (conf: {confidence:.2f})')

            # 生成FEN
            fen = self.fen_generator.generate_fen(piece_positions)

            # 解析FEN获取详细信息
            fen_info = self.fen_generator.parse_fen(fen)

            if fen_info:
                # 创建BoardState消息
                board_state_msg = BoardState()
                board_state_msg.header.stamp = msg.header.stamp
                board_state_msg.header.frame_id = 'world'
                board_state_msg.fen = fen
                board_state_msg.white_to_move = (fen_info['turn'] == 'w')
                board_state_msg.halfmove_clock = fen_info['halfmove']
                board_state_msg.fullmove_number = fen_info['fullmove']

                # 添加棋子位置信息
                for square_name, piece_symbol in fen_info['piece_positions'].items():
                    if piece_symbol != 'empty':
                        piece_pos = PiecePosition()
                        piece_pos.square = square_name
                        piece_pos.piece_type = piece_symbol

                        # TODO: 添加3D坐标(需要坐标转换器)
                        piece_pos.position = Point(x=0.0, y=0.0, z=0.0)
                        piece_pos.confidence = classification_results.get(square_name, (None, 0.0))[1]

                        board_state_msg.pieces.append(piece_pos)

                # 发布
                self.board_state_pub.publish(board_state_msg)
                self.current_board_state = board_state_msg

                self.get_logger().debug(f'Published board state: {fen}')

        except CvBridgeError as e:
            self.get_logger().error(f'CV Bridge error: {e}')
        except Exception as e:
            self.get_logger().error(f'Classification error: {e}')

    def handle_get_board_state(self, request, response):
        """处理获取棋盘状态服务请求"""
        if self.current_board_state:
            response.board_state = self.current_board_state
            response.success = True
            response.message = "Board state retrieved successfully"
        else:
            response.success = False
            response.message = "No board state available yet"

        return response


def main(args=None):
    """主函数"""
    rclpy.init(args=args)

    try:
        node = PieceClassifierNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
