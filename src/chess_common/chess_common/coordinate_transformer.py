#!/usr/bin/env python3
"""
坐标转换工具类
实现棋盘格子坐标、世界坐标和机械臂基座坐标之间的转换
"""

import rclpy
from rclpy.node import Node
from rclpy.duration import Duration
import tf2_ros
from tf2_ros import TransformException
import tf2_geometry_msgs
from geometry_msgs.msg import PointStamped
import yaml
import os


class CoordinateTransformer:
    """坐标系转换器"""

    def __init__(self, node=None, config_file=None):
        """
        初始化坐标转换器

        Args:
            node: ROS2 Node实例(可选,用于日志和TF)
            config_file: 配置文件路径,包含棋盘参数和标定结果
        """
        self.node = node

        if node:
            self.tf_buffer = tf2_ros.Buffer()
            self.tf_listener = tf2_ros.TransformListener(self.tf_buffer, node)
        else:
            self.tf_buffer = None
            self.tf_listener = None

        # 棋盘参数(默认值)
        self.board_origin_x = -140.0  # mm, a1格子的x坐标
        self.board_origin_y = -140.0  # mm, a1格子的y坐标
        self.square_size = 40.0       # mm, 每个格子的边长

        # 文件到索引的映射
        self.file_map = {
            'a': 0, 'b': 1, 'c': 2, 'd': 3,
            'e': 4, 'f': 5, 'g': 6, 'h': 7
        }

        # 加载配置文件
        if config_file and os.path.exists(config_file):
            self.load_config(config_file)
        else:
            self._log_warn("No config file provided or file not found, using default parameters")

    def _log_info(self, msg):
        """日志输出 - INFO"""
        if self.node:
            self.node.get_logger().info(msg)
        else:
            print(f"[INFO] {msg}")

    def _log_warn(self, msg):
        """日志输出 - WARN"""
        if self.node:
            self.node.get_logger().warn(msg)
        else:
            print(f"[WARN] {msg}")

    def _log_error(self, msg):
        """日志输出 - ERROR"""
        if self.node:
            self.node.get_logger().error(msg)
        else:
            print(f"[ERROR] {msg}")

    def load_config(self, config_file):
        """从配置文件加载参数"""
        try:
            with open(config_file, 'r') as f:
                config = yaml.safe_load(f)

            if 'board_origin_x' in config:
                self.board_origin_x = config['board_origin_x']
            if 'board_origin_y' in config:
                self.board_origin_y = config['board_origin_y']
            if 'square_size' in config:
                self.square_size = config['square_size']

            self._log_info(f"Loaded config from {config_file}")
            self._log_info(f"Board origin: ({self.board_origin_x}, {self.board_origin_y}), Square size: {self.square_size}")

        except Exception as e:
            self._log_error(f"Failed to load config: {e}")

    def chess_square_to_world(self, square_name):
        """
        将棋盘格子名称转换为世界坐标

        Args:
            square_name: 棋盘格子名称,如"e4"

        Returns:
            tuple: (x, y, z) 世界坐标,单位mm
        """
        if len(square_name) != 2:
            self._log_error(f"Invalid square name: {square_name}")
            return None

        file_char = square_name[0].lower()
        rank_char = square_name[1]

        if file_char not in self.file_map:
            self._log_error(f"Invalid file: {file_char}")
            return None

        try:
            rank_idx = int(rank_char) - 1
            if rank_idx < 0 or rank_idx > 7:
                raise ValueError
        except ValueError:
            self._log_error(f"Invalid rank: {rank_char}")
            return None

        file_idx = self.file_map[file_char]

        # 计算世界坐标
        x = self.board_origin_x + file_idx * self.square_size
        y = self.board_origin_y + rank_idx * self.square_size
        z = 0.0  # 棋盘平面

        return (x, y, z)

    def world_to_chess_square(self, x, y):
        """
        将世界坐标转换为最近的棋盘格子

        Args:
            x, y: 世界坐标(mm)

        Returns:
            str: 棋盘格子名称,如"e4"
        """
        # 计算相对于棋盘原点的偏移
        dx = x - self.board_origin_x
        dy = y - self.board_origin_y

        # 计算文件和排
        file_idx = int(round(dx / self.square_size))
        rank_idx = int(round(dy / self.square_size))

        # 边界检查
        if file_idx < 0 or file_idx > 7 or rank_idx < 0 or rank_idx > 7:
            self._log_warn(f"Position ({x}, {y}) is outside the board")
            return None

        # 转换为棋盘符号
        file_char = chr(ord('a') + file_idx)
        rank_char = str(rank_idx + 1)

        return file_char + rank_char

    def world_to_base(self, world_pos, timeout=1.0):
        """
        将世界坐标转换为机械臂基座坐标(使用TF)

        Args:
            world_pos: tuple (x, y, z) 世界坐标
            timeout: TF查询超时时间(秒)

        Returns:
            tuple: (x, y, z) 基座坐标,单位mm
        """
        if not self.tf_buffer:
            self._log_error("TF buffer not initialized. Need a ROS2 node.")
            return None

        try:
            # 创建世界坐标系中的点
            point_world = PointStamped()
            point_world.header.frame_id = 'world'
            point_world.header.stamp = rclpy.time.Time().to_msg()  # 获取最新的变换
            point_world.point.x = world_pos[0] / 1000.0  # 转换为米
            point_world.point.y = world_pos[1] / 1000.0
            point_world.point.z = world_pos[2] / 1000.0

            # 查询变换
            trans = self.tf_buffer.lookup_transform(
                'base_link',
                'world',
                rclpy.time.Time(),
                timeout=Duration(seconds=timeout)
            )

            # 应用变换
            point_base = tf2_geometry_msgs.do_transform_point(point_world, trans)

            # 转换回毫米
            return (
                point_base.point.x * 1000.0,
                point_base.point.y * 1000.0,
                point_base.point.z * 1000.0
            )

        except TransformException as e:
            self._log_error(f"TF lookup failed: {e}")
            return None

    def base_to_world(self, base_pos, timeout=1.0):
        """
        将机械臂基座坐标转换为世界坐标(使用TF)

        Args:
            base_pos: tuple (x, y, z) 基座坐标
            timeout: TF查询超时时间(秒)

        Returns:
            tuple: (x, y, z) 世界坐标,单位mm
        """
        if not self.tf_buffer:
            self._log_error("TF buffer not initialized. Need a ROS2 node.")
            return None

        try:
            # 创建基座坐标系中的点
            point_base = PointStamped()
            point_base.header.frame_id = 'base_link'
            point_base.header.stamp = rclpy.time.Time().to_msg()
            point_base.point.x = base_pos[0] / 1000.0  # 转换为米
            point_base.point.y = base_pos[1] / 1000.0
            point_base.point.z = base_pos[2] / 1000.0

            # 查询变换
            trans = self.tf_buffer.lookup_transform(
                'world',
                'base_link',
                rclpy.time.Time(),
                timeout=Duration(seconds=timeout)
            )

            # 应用变换
            point_world = tf2_geometry_msgs.do_transform_point(point_base, trans)

            # 转换回毫米
            return (
                point_world.point.x * 1000.0,
                point_world.point.y * 1000.0,
                point_world.point.z * 1000.0
            )

        except TransformException as e:
            self._log_error(f"TF lookup failed: {e}")
            return None

    def chess_square_to_base(self, square_name, timeout=1.0):
        """
        将棋盘格子直接转换为机械臂基座坐标

        Args:
            square_name: 棋盘格子名称,如"e4"
            timeout: TF查询超时时间(秒)

        Returns:
            tuple: (x, y, z) 基座坐标,单位mm
        """
        world_pos = self.chess_square_to_world(square_name)
        if world_pos is None:
            return None

        return self.world_to_base(world_pos, timeout)

    def get_cemetery_position(self, index):
        """
        获取"墓地"位置(用于放置被吃的棋子)

        Args:
            index: 墓地索引(0-15,最多16个被吃棋子)

        Returns:
            tuple: (x, y, z) 世界坐标
        """
        # 墓地位置在棋盘右侧
        cemetery_x = self.board_origin_x + 9 * self.square_size  # 棋盘外侧
        cemetery_y = self.board_origin_y + (index % 8) * self.square_size
        cemetery_z = 0.0

        return (cemetery_x, cemetery_y, cemetery_z)


def main():
    """测试代码"""
    rclpy.init()
    node = Node('coordinate_transformer_test')

    transformer = CoordinateTransformer(node=node)

    # 测试棋盘格子到世界坐标
    test_squares = ['a1', 'h8', 'e4', 'd4']
    for square in test_squares:
        world_pos = transformer.chess_square_to_world(square)
        print(f"{square} -> World: {world_pos}")

        if world_pos:
            # 反向测试
            square_back = transformer.world_to_chess_square(world_pos[0], world_pos[1])
            print(f"  World {world_pos[:2]} -> {square_back}")

    # 测试墓地位置
    print("\nCemetery positions:")
    for i in range(3):
        cem_pos = transformer.get_cemetery_position(i)
        print(f"Cemetery {i}: {cem_pos}")

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
