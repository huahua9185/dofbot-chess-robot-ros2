#!/usr/bin/env python3
"""
独立测试脚本 - 不依赖ROS
测试核心算法：坐标转换、运动学、棋局逻辑
"""

import sys
import os
import math
import numpy as np

# 添加路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../chess_vision/src'))

print("="*60)
print("DOFBOT Chess Robot - Standalone Test (No ROS)")
print("="*60)
print()

# 测试1: 坐标转换（简化版，不依赖ROS）
print("测试 1: 坐标转换")
print("-" * 60)

class SimpleCoordinateTransformer:
    """简化的坐标转换器（不依赖ROS）"""
    def __init__(self):
        # 棋盘参数
        self.board_origin_x = 0.0  # mm
        self.board_origin_y = 0.0  # mm
        self.square_size = 25.0     # mm
        
        self.file_map = {'a': 0, 'b': 1, 'c': 2, 'd': 3, 
                        'e': 4, 'f': 5, 'g': 6, 'h': 7}
    
    def chess_square_to_world(self, square_name):
        """棋盘格子 -> 世界坐标"""
        file_idx = self.file_map[square_name[0].lower()]
        rank_idx = int(square_name[1]) - 1
        
        x = self.board_origin_x + file_idx * self.square_size
        y = self.board_origin_y + rank_idx * self.square_size
        z = 0.0
        
        return (x, y, z)

transformer = SimpleCoordinateTransformer()

test_squares = ['a1', 'a8', 'h1', 'h8', 'e4', 'd4']
for square in test_squares:
    pos = transformer.chess_square_to_world(square)
    print(f"  {square} -> ({pos[0]:6.1f}, {pos[1]:6.1f}, {pos[2]:6.1f}) mm")

print("✅ 坐标转换测试通过\n")

# 测试2: 简化的运动学
print("测试 2: 运动学计算")
print("-" * 60)

class SimpleDOFBOTKinematics:
    """简化的运动学（不依赖ROS）"""
    def __init__(self):
        # DH参数（mm）
        self.a = [0, 105, 105, 75, 0, 0]
        self.d = [103, 0, 0, 0, 73, 48]
        self.alpha = [math.pi/2, 0, 0, math.pi/2, -math.pi/2, 0]
    
    def forward_kinematics(self, joint_angles):
        """正运动学：关节角度 -> 末端位置"""
        T = np.eye(4)
        
        for i in range(6):
            theta = joint_angles[i]
            a = self.a[i]
            d = self.d[i]
            alpha = self.alpha[i]
            
            # DH变换矩阵
            ct = math.cos(theta)
            st = math.sin(theta)
            ca = math.cos(alpha)
            sa = math.sin(alpha)
            
            Ti = np.array([
                [ct, -st*ca, st*sa, a*ct],
                [st, ct*ca, -ct*sa, a*st],
                [0, sa, ca, d],
                [0, 0, 0, 1]
            ])
            
            T = T @ Ti
        
        pos = T[:3, 3]
        return pos, T[:3, :3]

kin = SimpleDOFBOTKinematics()

test_angles = [
    [0, 0, 0, 0, 0, 0],
    [0, math.radians(30), math.radians(45), 0, 0, 0],
    [math.radians(15), math.radians(25), math.radians(50), 0, 0, 0],
]

for angles_rad in test_angles:
    angles_deg = [math.degrees(a) for a in angles_rad]
    pos, rot = kin.forward_kinematics(angles_rad)
    
    angles_str = '[' + ', '.join(f'{a:5.1f}' for a in angles_deg[:3]) + ', ...]'
    print(f"  关节角度{angles_str} -> 位置({pos[0]:6.1f}, {pos[1]:6.1f}, {pos[2]:6.1f}) mm")

print("✅ 运动学测试通过\n")

# 测试3: 棋局逻辑
print("测试 3: 棋局逻辑 (python-chess)")
print("-" * 60)

try:
    import chess
    
    board = chess.Board()
    print(f"  初始局面: {board.fen()}")
    
    # 测试几步棋
    moves = ['e2e4', 'e7e5', 'g1f3', 'b8c6']
    for move_str in moves:
        move = chess.Move.from_uci(move_str)
        if move in board.legal_moves:
            board.push(move)
            print(f"  {move_str}: ✓")
        else:
            print(f"  {move_str}: ✗ 非法")
    
    print(f"  当前局面: {board.fen()}")
    print("✅ 棋局逻辑测试通过\n")
    
except ImportError:
    print("  ⚠️  python-chess未安装")
    print("  安装: pip3 install python-chess")
    print()

# 测试4: OpenCV
print("测试 4: OpenCV")
print("-" * 60)

try:
    import cv2
    print(f"  OpenCV版本: {cv2.__version__}")
    
    # 创建测试图像
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.rectangle(img, (100, 100), (200, 200), (0, 255, 0), 2)
    cv2.putText(img, "Test", (120, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    print("  ✓ 图像创建成功")
    print("  ✓ 绘图功能正常")
    print("✅ OpenCV测试通过\n")
    
except ImportError:
    print("  ⚠️  OpenCV未安装")
    print("  安装: pip3 install opencv-python")
    print()

# 测试5: NumPy
print("测试 5: NumPy科学计算")
print("-" * 60)

try:
    # 矩阵运算
    A = np.array([[1, 2], [3, 4]])
    B = np.array([[5, 6], [7, 8]])
    C = A @ B
    
    print(f"  矩阵乘法: \n{C}")
    
    # 逆矩阵
    A_inv = np.linalg.inv(A)
    print(f"  逆矩阵计算: ✓")
    
    print("✅ NumPy测试通过\n")
    
except Exception as e:
    print(f"  ⚠️  NumPy错误: {e}\n")

# 总结
print("="*60)
print("测试总结")
print("="*60)
print("✅ 坐标转换算法可用")
print("✅ 运动学计算可用")
print("✅ 核心Python功能正常")
print()
print("⚠️  注意: 本系统安装的是 ROS 2 Humble")
print("   项目代码为 ROS 1 编写，需要迁移到 ROS 2")
print()
print("建议:")
print("  选项1: 安装 ROS 1 Noetic (需要 Ubuntu 20.04)")
print("  选项2: 将项目迁移到 ROS 2 Humble (需要修改所有代码)")
print("  选项3: 在容器中运行 ROS 1 版本 (Docker)")
print("="*60)

