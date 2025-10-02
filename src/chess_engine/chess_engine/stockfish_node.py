#!/usr/bin/env python3
"""
Stockfish AI引擎ROS 2节点
提供国际象棋走法计算服务
"""

import rclpy
from rclpy.node import Node
import chess
import chess.engine
from chess_msgs.srv import CalculateMove
from chess_msgs.msg import ChessMove
from std_msgs.msg import String


class StockfishNode(Node):
    """Stockfish引擎ROS 2节点"""

    def __init__(self):
        """初始化Stockfish节点"""
        super().__init__('stockfish_node')

        # 声明参数
        self.declare_parameter('engine_path', '/usr/games/stockfish')
        self.declare_parameter('skill_level', 10)  # 0-20
        self.declare_parameter('time_limit', 2.0)   # 秒
        self.declare_parameter('depth', 0)          # 搜索深度 (0表示不限制)

        # 获取参数
        self.engine_path = self.get_parameter('engine_path').value
        self.default_skill_level = self.get_parameter('skill_level').value
        self.default_time_limit = self.get_parameter('time_limit').value
        self.default_depth = self.get_parameter('depth').value
        if self.default_depth == 0:
            self.default_depth = None

        # 初始化Stockfish引擎
        self.engine = None
        self.engine_available = False

        try:
            self.engine = chess.engine.SimpleEngine.popen_uci(self.engine_path)
            self.engine_available = True

            # 配置引擎
            self.engine.configure({"Skill Level": self.default_skill_level})

            self.get_logger().info(f'Stockfish engine initialized: {self.engine_path}')
            self.get_logger().info(f'Default skill level: {self.default_skill_level}')
            self.get_logger().info(f'Default time limit: {self.default_time_limit}s')

        except FileNotFoundError:
            self.get_logger().error(f'Stockfish not found at {self.engine_path}')
            self.get_logger().error('Please install: sudo apt install stockfish')
            self.engine_available = False
        except Exception as e:
            self.get_logger().error(f'Failed to initialize Stockfish: {e}')
            self.engine_available = False

        # 创建服务
        self.calculate_service = self.create_service(
            CalculateMove,
            'chess/calculate_move',
            self.handle_calculate_move
        )

        # 创建发布者
        self.move_pub = self.create_publisher(ChessMove, 'chess/ai_move', 10)
        self.status_pub = self.create_publisher(String, 'chess/engine_status', 10)

        self.get_logger().info('Stockfish node ready')

    def handle_calculate_move(self, request, response):
        """
        处理走法计算请求

        Args:
            request: CalculateMove.Request
                - fen: 当前棋盘FEN
                - time_limit: 思考时间限制
                - skill_level: 难度等级

        Returns:
            CalculateMove.Response
        """
        if not self.engine_available:
            response.success = False
            response.message = "Stockfish engine not available"
            self.get_logger().error(response.message)
            return response

        try:
            # 解析FEN
            board = chess.Board(request.fen)

            if board.is_game_over():
                response.success = False
                response.message = "Game is already over"
                self.get_logger().warning(response.message)
                return response

            # 获取参数(使用请求中的参数或默认值)
            time_limit = request.time_limit if request.time_limit > 0 else self.default_time_limit
            skill_level = request.skill_level if request.skill_level >= 0 else self.default_skill_level

            # 设置技能等级
            if skill_level != self.default_skill_level:
                self.engine.configure({"Skill Level": skill_level})

            self.get_logger().info(f'Calculating move for FEN: {request.fen}')
            self.get_logger().info(f'Skill level: {skill_level}, Time limit: {time_limit}s')

            # 计算最优走法
            limit = chess.engine.Limit(time=time_limit)
            if self.default_depth:
                limit = chess.engine.Limit(time=time_limit, depth=self.default_depth)

            result = self.engine.play(board, limit)

            if result.move is None:
                response.success = False
                response.message = "No legal moves available"
                self.get_logger().error(response.message)
                return response

            # 构造走法消息
            move = result.move
            response.move.from_square = chess.square_name(move.from_square)
            response.move.to_square = chess.square_name(move.to_square)
            response.move.uci = move.uci()

            # 设置走法类型
            response.move.is_capture = board.is_capture(move)
            response.move.is_castling = board.is_castling(move)
            response.move.is_en_passant = board.is_en_passant(move)

            # 升变
            if move.promotion:
                response.move.promotion = chess.piece_symbol(move.promotion).upper()

            # 局面评估(如果可用)
            try:
                info = self.engine.analyse(board, limit)
                if 'score' in info:
                    score = info['score'].relative
                    # 转换为厘兵(centipawns)
                    if score.is_mate():
                        response.evaluation = 10000.0 if score.mate() > 0 else -10000.0
                    else:
                        response.evaluation = float(score.score()) / 100.0
                else:
                    response.evaluation = 0.0
            except Exception as e:
                self.get_logger().warning(f'Failed to get evaluation: {e}')
                response.evaluation = 0.0

            response.success = True
            response.message = f"Move calculated: {response.move.uci}"

            self.get_logger().info(f'Best move: {response.move.uci} (eval: {response.evaluation:.2f})')

            # 发布走法
            self.move_pub.publish(response.move)

            # 恢复默认技能等级
            if skill_level != self.default_skill_level:
                self.engine.configure({"Skill Level": self.default_skill_level})

            return response

        except ValueError as e:
            response.success = False
            response.message = f"Invalid FEN: {e}"
            self.get_logger().error(response.message)
            return response
        except Exception as e:
            response.success = False
            response.message = f"Calculation failed: {e}"
            self.get_logger().error(response.message)
            return response

    def analyze_position(self, fen, depth=20):
        """
        分析局面

        Args:
            fen: 棋盘FEN
            depth: 分析深度

        Returns:
            dict: 分析结果
        """
        if not self.engine_available:
            return None

        try:
            board = chess.Board(fen)
            limit = chess.engine.Limit(depth=depth)
            info = self.engine.analyse(board, limit)

            analysis = {
                'score': None,
                'best_move': None,
                'pv': []  # Principal variation
            }

            if 'score' in info:
                score = info['score'].relative
                if score.is_mate():
                    analysis['score'] = f"Mate in {score.mate()}"
                else:
                    analysis['score'] = score.score() / 100.0

            if 'pv' in info and len(info['pv']) > 0:
                analysis['best_move'] = info['pv'][0].uci()
                analysis['pv'] = [move.uci() for move in info['pv']]

            return analysis

        except Exception as e:
            self.get_logger().error(f'Analysis failed: {e}')
            return None

    def get_legal_moves(self, fen):
        """
        获取所有合法走法

        Args:
            fen: 棋盘FEN

        Returns:
            list: UCI格式的合法走法列表
        """
        try:
            board = chess.Board(fen)
            legal_moves = [move.uci() for move in board.legal_moves]
            return legal_moves
        except Exception as e:
            self.get_logger().error(f'Failed to get legal moves: {e}')
            return []

    def shutdown(self):
        """关闭引擎"""
        self.get_logger().info('Shutting down Stockfish engine')

        if self.engine:
            try:
                self.engine.quit()
            except Exception as e:
                self.get_logger().error(f'Error closing engine: {e}')

    def __del__(self):
        """析构函数"""
        self.shutdown()


def main(args=None):
    """主函数"""
    rclpy.init(args=args)

    node = StockfishNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.shutdown()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
