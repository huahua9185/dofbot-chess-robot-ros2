#!/usr/bin/env python3
"""
FEN (Forsyth-Edwards Notation) 格式生成器
将视觉识别的棋盘状态转换为FEN字符串
"""

import logging


class FENGenerator:
    """FEN格式生成器"""

    def __init__(self):
        """初始化FEN生成器"""
        pass

    def generate_fen(self, piece_positions, turn='w', castling='KQkq',
                     en_passant='-', halfmove=0, fullmove=1):
        """
        从棋子位置生成FEN字符串

        Args:
            piece_positions: dict {square_name: piece_symbol}
                           例如: {'e2': 'P', 'e7': 'p', 'a1': 'empty'}
            turn: 当前轮到谁走 ('w' 或 'b')
            castling: 王车易位权限 (如 'KQkq', '-')
            en_passant: 吃过路兵目标格 (如 'e3', '-')
            halfmove: 半回合计数(50回合规则)
            fullmove: 完整回合数

        Returns:
            str: FEN字符串
        """
        # 1. 生成棋盘部分
        board_fen = self._generate_board_fen(piece_positions)

        # 2. 组合完整FEN
        fen = f"{board_fen} {turn} {castling} {en_passant} {halfmove} {fullmove}"

        return fen

    def _generate_board_fen(self, piece_positions):
        """生成FEN的棋盘部分"""
        # 初始化8x8棋盘
        board = []
        for rank in range(8):
            board.append(['empty'] * 8)

        # 填充棋盘
        for square_name, piece_symbol in piece_positions.items():
            if piece_symbol != 'empty' and piece_symbol is not None:
                file_idx, rank_idx = self._square_to_indices(square_name)
                if file_idx is not None and rank_idx is not None:
                    board[rank_idx][file_idx] = piece_symbol

        # 转换为FEN格式
        fen_ranks = []
        for rank_idx in range(7, -1, -1):  # 从第8排到第1排
            rank_fen = ""
            empty_count = 0

            for file_idx in range(8):  # 从a列到h列
                piece = board[rank_idx][file_idx]

                if piece == 'empty' or piece is None:
                    empty_count += 1
                else:
                    if empty_count > 0:
                        rank_fen += str(empty_count)
                        empty_count = 0
                    rank_fen += piece

            # 处理行末的空格
            if empty_count > 0:
                rank_fen += str(empty_count)

            fen_ranks.append(rank_fen)

        # 用斜杠连接各排
        board_fen = '/'.join(fen_ranks)

        return board_fen

    def _square_to_indices(self, square_name):
        """将格子名称转换为数组索引"""
        if len(square_name) != 2:
            logging.warning(f"Invalid square name: {square_name}")
            return None, None

        file_char = square_name[0].lower()
        rank_char = square_name[1]

        # 文件索引 (a=0, b=1, ..., h=7)
        if file_char < 'a' or file_char > 'h':
            logging.warning(f"Invalid file: {file_char}")
            return None, None
        file_idx = ord(file_char) - ord('a')

        # 排索引 (1=0, 2=1, ..., 8=7)
        try:
            rank_idx = int(rank_char) - 1
            if rank_idx < 0 or rank_idx > 7:
                raise ValueError
        except ValueError:
            logging.warning(f"Invalid rank: {rank_char}")
            return None, None

        return file_idx, rank_idx

    def parse_fen(self, fen):
        """
        解析FEN字符串为字典格式

        Args:
            fen: FEN字符串

        Returns:
            dict: 包含棋盘状态的字典
        """
        try:
            parts = fen.split()

            if len(parts) < 1:
                logging.error("Invalid FEN: empty string")
                return None

            board_fen = parts[0]
            turn = parts[1] if len(parts) > 1 else 'w'
            castling = parts[2] if len(parts) > 2 else '-'
            en_passant = parts[3] if len(parts) > 3 else '-'
            halfmove = int(parts[4]) if len(parts) > 4 else 0
            fullmove = int(parts[5]) if len(parts) > 5 else 1

            # 解析棋盘
            piece_positions = self._parse_board_fen(board_fen)

            return {
                'piece_positions': piece_positions,
                'turn': turn,
                'castling': castling,
                'en_passant': en_passant,
                'halfmove': halfmove,
                'fullmove': fullmove
            }

        except Exception as e:
            logging.error(f"Failed to parse FEN: {e}")
            return None

    def _parse_board_fen(self, board_fen):
        """解析FEN的棋盘部分"""
        piece_positions = {}

        ranks = board_fen.split('/')

        if len(ranks) != 8:
            logging.error(f"Invalid board FEN: expected 8 ranks, got {len(ranks)}")
            return piece_positions

        files = 'abcdefgh'

        for rank_idx, rank_fen in enumerate(ranks):
            rank_number = 8 - rank_idx  # FEN从第8排开始
            file_idx = 0

            for char in rank_fen:
                if char.isdigit():
                    # 数字表示连续的空格
                    empty_count = int(char)
                    for _ in range(empty_count):
                        if file_idx < 8:
                            square_name = files[file_idx] + str(rank_number)
                            piece_positions[square_name] = 'empty'
                            file_idx += 1
                else:
                    # 字母表示棋子
                    if file_idx < 8:
                        square_name = files[file_idx] + str(rank_number)
                        piece_positions[square_name] = char
                        file_idx += 1

        return piece_positions

    def validate_fen(self, fen):
        """
        验证FEN字符串是否有效

        Args:
            fen: FEN字符串

        Returns:
            tuple: (is_valid, error_message)
        """
        try:
            parts = fen.split()

            if len(parts) < 1:
                return False, "FEN is empty"

            if len(parts) < 6:
                return False, f"FEN has only {len(parts)} fields, expected 6"

            # 验证棋盘部分
            board_fen = parts[0]
            ranks = board_fen.split('/')

            if len(ranks) != 8:
                return False, f"Board has {len(ranks)} ranks, expected 8"

            for rank in ranks:
                file_count = 0
                for char in rank:
                    if char.isdigit():
                        file_count += int(char)
                    elif char in 'pnbrqkPNBRQK':
                        file_count += 1
                    else:
                        return False, f"Invalid character in board: {char}"

                if file_count != 8:
                    return False, f"Rank has {file_count} squares, expected 8"

            # 验证轮次
            turn = parts[1]
            if turn not in ['w', 'b']:
                return False, f"Invalid turn: {turn}"

            # 验证王车易位
            castling = parts[2]
            if castling != '-':
                for char in castling:
                    if char not in 'KQkq':
                        return False, f"Invalid castling character: {char}"

            # 验证吃过路兵
            en_passant = parts[3]
            if en_passant != '-':
                if len(en_passant) != 2:
                    return False, f"Invalid en passant square: {en_passant}"
                if en_passant[0] not in 'abcdefgh' or en_passant[1] not in '36':
                    return False, f"Invalid en passant square: {en_passant}"

            # 验证半回合计数
            try:
                halfmove = int(parts[4])
                if halfmove < 0:
                    return False, "Halfmove count cannot be negative"
            except ValueError:
                return False, f"Invalid halfmove count: {parts[4]}"

            # 验证完整回合数
            try:
                fullmove = int(parts[5])
                if fullmove < 1:
                    return False, "Fullmove number must be at least 1"
            except ValueError:
                return False, f"Invalid fullmove number: {parts[5]}"

            return True, "Valid FEN"

        except Exception as e:
            return False, f"Exception during validation: {e}"


if __name__ == '__main__':
    """测试代码"""
    generator = FENGenerator()

    # 测试1: 生成初始局面的FEN
    print("Test 1: Generate starting position FEN")
    starting_positions = {
        # 白方
        'a1': 'R', 'b1': 'N', 'c1': 'B', 'd1': 'Q', 'e1': 'K', 'f1': 'B', 'g1': 'N', 'h1': 'R',
        'a2': 'P', 'b2': 'P', 'c2': 'P', 'd2': 'P', 'e2': 'P', 'f2': 'P', 'g2': 'P', 'h2': 'P',
        # 黑方
        'a8': 'r', 'b8': 'n', 'c8': 'b', 'd8': 'q', 'e8': 'k', 'f8': 'b', 'g8': 'n', 'h8': 'r',
        'a7': 'p', 'b7': 'p', 'c7': 'p', 'd7': 'p', 'e7': 'p', 'f7': 'p', 'g7': 'p', 'h7': 'p',
    }

    fen = generator.generate_fen(starting_positions)
    print(f"Generated FEN: {fen}")

    expected_fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    print(f"Expected FEN:  {expected_fen}")
    print(f"Match: {fen == expected_fen}\n")

    # 测试2: 验证FEN
    print("Test 2: Validate FEN")
    valid, msg = generator.validate_fen(fen)
    print(f"Valid: {valid}, Message: {msg}\n")

    # 测试3: 解析FEN
    print("Test 3: Parse FEN")
    parsed = generator.parse_fen(fen)
    if parsed:
        print(f"Turn: {parsed['turn']}")
        print(f"Castling: {parsed['castling']}")
        print(f"Piece count: {len([p for p in parsed['piece_positions'].values() if p != 'empty'])}")
        print(f"e2 = {parsed['piece_positions'].get('e2', 'unknown')}")
        print(f"e4 = {parsed['piece_positions'].get('e4', 'unknown')}")

    # 测试4: 测试e2-e4后的局面
    print("\nTest 4: Generate FEN after e2-e4")
    positions_after_e4 = starting_positions.copy()
    positions_after_e4['e2'] = 'empty'
    positions_after_e4['e4'] = 'P'

    fen_after_e4 = generator.generate_fen(positions_after_e4, turn='b', en_passant='e3')
    print(f"FEN after e2-e4: {fen_after_e4}")

    valid, msg = generator.validate_fen(fen_after_e4)
    print(f"Valid: {valid}, Message: {msg}")
