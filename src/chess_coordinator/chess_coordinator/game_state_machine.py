#!/usr/bin/env python3
"""
游戏状态机
管理国际象棋对弈的完整流程
"""

import logging
import chess
from enum import Enum


class GameState(Enum):
    """游戏状态枚举"""
    IDLE = 0                 # 空闲状态
    WAIT_HUMAN_MOVE = 1      # 等待人类走棋
    DETECTING_MOVE = 2       # 检测走法
    VALIDATING_MOVE = 3      # 验证走法
    AI_THINKING = 4          # AI思考中
    ROBOT_MOVING = 5         # 机械臂移动中
    CHECK_GAME_OVER = 6      # 检查游戏结束
    GAME_FINISHED = 7        # 游戏结束
    ERROR = 8                # 错误状态


class GameStateMachine:
    """游戏状态机"""

    def __init__(self):
        """初始化状态机"""
        self.state = GameState.IDLE
        self.board = chess.Board()  # 国际象棋棋盘

        # 玩家颜色
        self.human_color = chess.WHITE
        self.robot_color = chess.BLACK

        # 当前走法
        self.current_move = None

        # 错误计数
        self.error_count = 0
        self.max_errors = 3

        # 状态回调
        self.state_callbacks = {}

    def set_human_color(self, color):
        """
        设置人类玩家颜色

        Args:
            color: chess.WHITE 或 chess.BLACK
        """
        self.human_color = color
        self.robot_color = not color
        logging.info(f"Human plays: {'White' if color == chess.WHITE else 'Black'}")

    def register_callback(self, state, callback):
        """
        注册状态回调函数

        Args:
            state: GameState
            callback: 回调函数
        """
        self.state_callbacks[state] = callback

    def transition_to(self, new_state):
        """
        转换到新状态

        Args:
            new_state: 新状态(GameState)
        """
        old_state = self.state
        self.state = new_state

        logging.info(f"State transition: {old_state.name} -> {new_state.name}")

        # 调用状态回调
        if new_state in self.state_callbacks:
            try:
                self.state_callbacks[new_state]()
            except Exception as e:
                logging.error(f"State callback error: {e}")

    def run_cycle(self):
        """
        执行一个状态机循环

        Returns:
            bool: 是否继续运行
        """
        if self.state == GameState.IDLE:
            return self._handle_idle()

        elif self.state == GameState.WAIT_HUMAN_MOVE:
            return self._handle_wait_human()

        elif self.state == GameState.DETECTING_MOVE:
            return self._handle_detect_move()

        elif self.state == GameState.VALIDATING_MOVE:
            return self._handle_validate_move()

        elif self.state == GameState.AI_THINKING:
            return self._handle_ai_thinking()

        elif self.state == GameState.ROBOT_MOVING:
            return self._handle_robot_moving()

        elif self.state == GameState.CHECK_GAME_OVER:
            return self._handle_check_game_over()

        elif self.state == GameState.GAME_FINISHED:
            return self._handle_game_finished()

        elif self.state == GameState.ERROR:
            return self._handle_error()

        return True

    def _handle_idle(self):
        """处理空闲状态"""
        logging.info("Game ready. Waiting for start signal...")

        # 等待开始信号(这里简化处理,实际应该监听话题或服务)
        # 假设自动开始
        import time; time.sleep(1.0)

        # 检查谁先走
        if self.board.turn == self.human_color:
            self.transition_to(GameState.WAIT_HUMAN_MOVE)
        else:
            self.transition_to(GameState.AI_THINKING)

        return True

    def _handle_wait_human(self):
        """处理等待人类走棋"""
        logging.info("Waiting for human move...")

        # 这里应该监控视觉系统检测到的棋盘变化
        # 简化处理:假设检测到变化
        import time; time.sleep(0.5)

        # 检测到变化,转到检测走法状态
        self.transition_to(GameState.DETECTING_MOVE)

        return True

    def _handle_detect_move(self):
        """处理检测走法"""
        logging.info("Detecting human move...")

        # 这里应该调用视觉系统识别走法
        # 简化处理:返回None表示检测失败
        detected_move = self._vision_detect_move()

        if detected_move:
            self.current_move = detected_move
            self.transition_to(GameState.VALIDATING_MOVE)
        else:
            logging.warning("Failed to detect move, retrying...")
            self.error_count += 1

            if self.error_count >= self.max_errors:
                logging.error("Too many detection failures")
                self.transition_to(GameState.ERROR)
            else:
                # 重试
                self.transition_to(GameState.WAIT_HUMAN_MOVE)

        return True

    def _handle_validate_move(self):
        """处理验证走法"""
        logging.info(f"Validating move: {self.current_move}")

        # 验证走法是否合法
        try:
            if self.current_move in self.board.legal_moves:
                # 走法合法,执行
                self.board.push(self.current_move)
                logging.info(f"Move {self.current_move.uci()} is legal and applied")

                self.error_count = 0  # 重置错误计数
                self.transition_to(GameState.CHECK_GAME_OVER)
            else:
                logging.error(f"Illegal move detected: {self.current_move}")
                # 提示用户重新走
                self.error_count += 1

                if self.error_count >= self.max_errors:
                    self.transition_to(GameState.ERROR)
                else:
                    self.transition_to(GameState.WAIT_HUMAN_MOVE)

        except Exception as e:
            logging.error(f"Move validation error: {e}")
            self.transition_to(GameState.ERROR)

        return True

    def _handle_ai_thinking(self):
        """处理AI思考"""
        logging.info("AI is thinking...")

        # 这里应该调用Stockfish服务计算走法
        ai_move = self._calculate_ai_move()

        if ai_move:
            self.current_move = ai_move
            self.board.push(ai_move)
            logging.info(f"AI move: {ai_move.uci()}")

            self.transition_to(GameState.ROBOT_MOVING)
        else:
            logging.error("AI failed to calculate move")
            self.transition_to(GameState.ERROR)

        return True

    def _handle_robot_moving(self):
        """处理机械臂移动"""
        logging.info(f"Robot executing move: {self.current_move}")

        # 这里应该调用机械臂控制执行走法
        success = self._execute_robot_move(self.current_move)

        if success:
            logging.info("Robot move completed")
            self.transition_to(GameState.CHECK_GAME_OVER)
        else:
            logging.error("Robot move failed")
            self.transition_to(GameState.ERROR)

        return True

    def _handle_check_game_over(self):
        """处理游戏结束检查"""
        if self.board.is_game_over():
            logging.info("Game is over!")
            self._announce_result()
            self.transition_to(GameState.GAME_FINISHED)
        else:
            # 游戏继续,切换轮次
            if self.board.turn == self.human_color:
                self.transition_to(GameState.WAIT_HUMAN_MOVE)
            else:
                self.transition_to(GameState.AI_THINKING)

        return True

    def _handle_game_finished(self):
        """处理游戏结束"""
        logging.info("Game finished. Waiting for reset...")
        # 游戏结束,停止状态机
        return False

    def _handle_error(self):
        """处理错误状态"""
        logging.error("Error state. Manual intervention needed.")
        logging.info("Please check the system and reset.")

        # 等待重置
        return False

    def _vision_detect_move(self):
        """
        调用视觉系统检测走法

        Returns:
            chess.Move 或 None
        """
        # TODO: 实际实现应该调用视觉识别服务
        # 这里返回None表示未实现
        return None

    def _calculate_ai_move(self):
        """
        调用AI计算走法

        Returns:
            chess.Move 或 None
        """
        # TODO: 实际实现应该调用Stockfish服务
        # 这里返回一个随机合法走法作为演示
        legal_moves = list(self.board.legal_moves)
        if legal_moves:
            import random
            return random.choice(legal_moves)
        return None

    def _execute_robot_move(self, move):
        """
        执行机械臂走法

        Args:
            move: chess.Move

        Returns:
            bool: 是否成功
        """
        # TODO: 实际实现应该调用机械臂控制服务
        import time; time.sleep(1.0)  # 模拟移动时间
        return True

    def _announce_result(self):
        """宣布对局结果"""
        result = self.board.result()
        outcome = self.board.outcome()

        logging.info(f"Result: {result}")

        if outcome:
            if outcome.winner == chess.WHITE:
                logging.info("White wins!")
            elif outcome.winner == chess.BLACK:
                logging.info("Black wins!")
            else:
                logging.info("Draw!")

            # 输出结束原因
            if self.board.is_checkmate():
                logging.info("Reason: Checkmate")
            elif self.board.is_stalemate():
                logging.info("Reason: Stalemate")
            elif self.board.is_insufficient_material():
                logging.info("Reason: Insufficient material")
            elif self.board.is_fifty_moves():
                logging.info("Reason: Fifty-move rule")
            elif self.board.is_repetition():
                logging.info("Reason: Threefold repetition")

    def get_fen(self):
        """获取当前棋盘FEN"""
        return self.board.fen()

    def get_legal_moves(self):
        """获取所有合法走法"""
        return list(self.board.legal_moves)

    def reset(self):
        """重置游戏"""
        logging.info("Resetting game...")
        self.board.reset()
        self.state = GameState.IDLE
        self.current_move = None
        self.error_count = 0

    def get_state_description(self):
        """获取当前状态描述"""
        descriptions = {
            GameState.IDLE: "Waiting to start",
            GameState.WAIT_HUMAN_MOVE: "Waiting for human move",
            GameState.DETECTING_MOVE: "Detecting move",
            GameState.VALIDATING_MOVE: "Validating move",
            GameState.AI_THINKING: "AI is thinking",
            GameState.ROBOT_MOVING: "Robot is moving",
            GameState.CHECK_GAME_OVER: "Checking game status",
            GameState.GAME_FINISHED: "Game finished",
            GameState.ERROR: "Error - manual intervention needed"
        }
        return descriptions.get(self.state, "Unknown state")


if __name__ == '__main__':
    """测试代码"""
    rospy.init_node('game_state_machine_test')

    # 创建状态机
    sm = GameStateMachine()

    # 设置人类玩白方
    sm.set_human_color(chess.WHITE)

    # 运行几个循环测试状态转换
    print(f"Initial state: {sm.state.name}")
    print(f"Initial FEN: {sm.get_fen()}\n")

    for i in range(5):
        print(f"\n--- Cycle {i + 1} ---")
        print(f"State: {sm.state.name}")
        print(f"Description: {sm.get_state_description()}")

        if not sm.run_cycle():
            print("State machine stopped")
            break

        import time; time.sleep(0.5)

    print(f"\nFinal state: {sm.state.name}")
    print(f"Final FEN: {sm.get_fen()}")
