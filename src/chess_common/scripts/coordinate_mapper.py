#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
坐标映射验证工具
用于验证棋盘格子 → 世界坐标 → 机械臂基座坐标的转换精度
"""

import rospy
import numpy as np
import yaml
import cv2
import argparse
import sys
from pathlib import Path
import tf2_ros
from geometry_msgs.msg import PointStamped, TransformStamped
from visualization_msgs.msg import Marker, MarkerArray
from std_msgs.msg import ColorRGBA

# 添加路径以导入项目模块
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

class CoordinateMapper:
    """坐标映射验证器"""

    def __init__(self, config_file='../config/chess_positions.yaml'):
        """
        Args:
            config_file: 棋盘位置配置文件路径
        """
        self.config_file = config_file
        self.config = self.load_config()

        # 棋盘参数
        self.board_origin_x = self.config.get('board_origin_x', -140)
        self.board_origin_y = self.config.get('board_origin_y', -140)
        self.square_size = self.config.get('square_size', 40)

        # TF
        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer)

        # ROS发布器
        self.marker_pub = rospy.Publisher('/chess/coordinate_markers', MarkerArray, queue_size=10)

        print("📍 坐标映射验证器初始化完成")

    def load_config(self):
        """加载配置文件"""
        config_path = Path(__file__).parent / self.config_file
        if config_path.exists():
            with open(config_path, 'r') as f:
                return yaml.safe_load(f) or {}
        else:
            print(f"⚠️  配置文件不存在: {config_path}")
            return {}

    def chess_square_to_world(self, square_name):
        """
        棋盘格子转世界坐标

        Args:
            square_name: 棋盘格子名称, 如 "e4"

        Returns:
            (x, y, z) 世界坐标(mm)
        """
        file_map = {'a': 0, 'b': 1, 'c': 2, 'd': 3,
                    'e': 4, 'f': 5, 'g': 6, 'h': 7}

        if len(square_name) != 2 or square_name[0] not in file_map:
            raise ValueError(f"无效的棋盘格子名称: {square_name}")

        file_idx = file_map[square_name[0]]
        rank_idx = int(square_name[1]) - 1

        x = self.board_origin_x + file_idx * self.square_size
        y = self.board_origin_y + rank_idx * self.square_size
        z = 0  # 棋盘平面

        return (x, y, z)

    def world_to_base(self, world_pos, timeout=1.0):
        """
        世界坐标转机械臂基座坐标

        Args:
            world_pos: (x, y, z) 世界坐标
            timeout: TF查询超时时间(秒)

        Returns:
            (x, y, z) 机械臂基座坐标, 或 None 如果转换失败
        """
        try:
            # 创建世界坐标点
            point_world = PointStamped()
            point_world.header.frame_id = "world"
            point_world.header.stamp = rospy.Time(0)
            point_world.point.x = world_pos[0] / 1000.0  # mm -> m
            point_world.point.y = world_pos[1] / 1000.0
            point_world.point.z = world_pos[2] / 1000.0

            # TF转换
            trans = self.tf_buffer.lookup_transform(
                'base_link', 'world',
                rospy.Time(0),
                rospy.Duration(timeout)
            )

            # 应用变换
            point_base = self.tf_buffer.transform(point_world, 'base_link', rospy.Duration(timeout))

            return (
                point_base.point.x * 1000,  # m -> mm
                point_base.point.y * 1000,
                point_base.point.z * 1000
            )

        except (tf2_ros.LookupException, tf2_ros.ConnectivityException,
                tf2_ros.ExtrapolationException) as e:
            print(f"❌ TF转换失败: {e}")
            return None

    def verify_square(self, square_name):
        """验证单个棋盘格子的坐标映射"""
        print(f"\n🔍 验证格子: {square_name}")
        print("-" * 50)

        # 1. 格子 → 世界坐标
        world_pos = self.chess_square_to_world(square_name)
        print(f"   世界坐标: ({world_pos[0]:.1f}, {world_pos[1]:.1f}, {world_pos[2]:.1f}) mm")

        # 2. 世界坐标 → 机械臂基座坐标
        base_pos = self.world_to_base(world_pos)
        if base_pos:
            print(f"   基座坐标: ({base_pos[0]:.1f}, {base_pos[1]:.1f}, {base_pos[2]:.1f}) mm")
            return world_pos, base_pos
        else:
            print("   ❌ 无法转换到基座坐标")
            return world_pos, None

    def verify_all_squares(self):
        """验证所有64个格子的坐标映射"""
        print("\n📋 验证所有棋盘格子坐标映射")
        print("=" * 60)

        results = {}
        success_count = 0
        fail_count = 0

        for file_letter in 'abcdefgh':
            for rank_num in range(1, 9):
                square_name = f"{file_letter}{rank_num}"
                world_pos, base_pos = self.verify_square(square_name)

                if base_pos:
                    success_count += 1
                    results[square_name] = {
                        'world': world_pos,
                        'base': base_pos
                    }
                else:
                    fail_count += 1

        print("\n" + "=" * 60)
        print(f"✅ 成功: {success_count}/64")
        print(f"❌ 失败: {fail_count}/64")

        return results

    def visualize_coordinates(self, results):
        """在RViz中可视化坐标映射"""
        marker_array = MarkerArray()

        marker_id = 0

        # 为每个格子创建一个标记
        for square_name, coords in results.items():
            # 世界坐标标记
            marker_world = Marker()
            marker_world.header.frame_id = "world"
            marker_world.header.stamp = rospy.Time.now()
            marker_world.ns = "world_coordinates"
            marker_world.id = marker_id
            marker_world.type = Marker.SPHERE
            marker_world.action = Marker.ADD

            marker_world.pose.position.x = coords['world'][0] / 1000.0  # mm -> m
            marker_world.pose.position.y = coords['world'][1] / 1000.0
            marker_world.pose.position.z = coords['world'][2] / 1000.0
            marker_world.pose.orientation.w = 1.0

            marker_world.scale.x = 0.01
            marker_world.scale.y = 0.01
            marker_world.scale.z = 0.01

            marker_world.color = ColorRGBA(0.0, 1.0, 0.0, 0.8)  # 绿色

            marker_array.markers.append(marker_world)
            marker_id += 1

            # 文本标记
            text_marker = Marker()
            text_marker.header.frame_id = "world"
            text_marker.header.stamp = rospy.Time.now()
            text_marker.ns = "square_labels"
            text_marker.id = marker_id
            text_marker.type = Marker.TEXT_VIEW_FACING
            text_marker.action = Marker.ADD

            text_marker.pose.position.x = coords['world'][0] / 1000.0
            text_marker.pose.position.y = coords['world'][1] / 1000.0
            text_marker.pose.position.z = (coords['world'][2] / 1000.0) + 0.02
            text_marker.pose.orientation.w = 1.0

            text_marker.scale.z = 0.015  # 文本高度

            text_marker.color = ColorRGBA(1.0, 1.0, 1.0, 1.0)  # 白色
            text_marker.text = square_name

            marker_array.markers.append(text_marker)
            marker_id += 1

        # 发布标记
        self.marker_pub.publish(marker_array)
        print("\n✅ 坐标可视化已发布到 /chess/coordinate_markers")
        print("   请在RViz中添加MarkerArray显示")

    def calculate_mapping_error(self, ground_truth_file=None):
        """
        计算坐标映射误差

        Args:
            ground_truth_file: 真实坐标文件(可选)
        """
        if ground_truth_file is None:
            print("\n⚠️  未提供真实坐标文件, 跳过误差计算")
            return

        # 加载真实坐标
        with open(ground_truth_file, 'r') as f:
            ground_truth = yaml.safe_load(f)

        print("\n📊 计算映射误差")
        print("=" * 60)

        errors = []

        for square_name, gt_coords in ground_truth.items():
            # 计算坐标
            world_pos = self.chess_square_to_world(square_name)
            base_pos = self.world_to_base(world_pos)

            if base_pos:
                # 计算误差
                error = np.linalg.norm(
                    np.array(base_pos) - np.array(gt_coords['base'])
                )
                errors.append(error)

                if error > 5.0:  # 误差大于5mm
                    print(f"   ⚠️  {square_name}: 误差 {error:.2f} mm (超过阈值)")

        if errors:
            mean_error = np.mean(errors)
            max_error = np.max(errors)
            std_error = np.std(errors)

            print("\n误差统计:")
            print(f"   - 平均误差: {mean_error:.2f} mm")
            print(f"   - 最大误差: {max_error:.2f} mm")
            print(f"   - 标准差: {std_error:.2f} mm")

            if mean_error < 2.0:
                print("\n✅ 映射精度优秀 (< 2mm)")
            elif mean_error < 5.0:
                print("\n✅ 映射精度良好 (< 5mm)")
            else:
                print("\n⚠️  映射精度需要改进 (> 5mm)")

    def interactive_test(self):
        """交互式测试坐标映射"""
        print("\n🎮 交互式坐标映射测试")
        print("=" * 60)
        print("输入棋盘格子名称 (如 'e4'), 或输入 'q' 退出\n")

        while True:
            try:
                square_name = input("请输入格子名称: ").strip().lower()

                if square_name == 'q':
                    break

                if len(square_name) != 2:
                    print("❌ 无效输入, 请输入如 'e4' 的格式")
                    continue

                world_pos, base_pos = self.verify_square(square_name)

            except ValueError as e:
                print(f"❌ 错误: {e}")
            except KeyboardInterrupt:
                print("\n\n退出测试")
                break

        print("\n测试结束")


def main():
    parser = argparse.ArgumentParser(description='坐标映射验证工具')
    parser.add_argument('--mode', type=str,
                       choices=['single', 'all', 'visualize', 'error', 'interactive'],
                       default='interactive',
                       help='验证模式')
    parser.add_argument('--square', type=str, help='单个格子名称 (用于single模式)')
    parser.add_argument('--config', type=str,
                       default='../config/chess_positions.yaml',
                       help='配置文件路径')
    parser.add_argument('--ground-truth', type=str, help='真实坐标文件 (用于error模式)')

    args = parser.parse_args()

    # 初始化ROS节点
    rospy.init_node('coordinate_mapper', anonymous=True)

    # 创建坐标映射器
    mapper = CoordinateMapper(config_file=args.config)

    # 等待TF树建立
    print("\n⏳ 等待TF树建立...")
    rospy.sleep(2.0)

    # 执行验证
    if args.mode == 'single':
        if not args.square:
            print("❌ single模式需要指定 --square 参数")
            return 1
        mapper.verify_square(args.square)

    elif args.mode == 'all':
        results = mapper.verify_all_squares()

    elif args.mode == 'visualize':
        results = mapper.verify_all_squares()
        mapper.visualize_coordinates(results)
        print("\n保持节点运行以显示可视化...")
        rospy.spin()

    elif args.mode == 'error':
        if not args.ground_truth:
            print("❌ error模式需要指定 --ground-truth 参数")
            return 1
        mapper.calculate_mapping_error(args.ground_truth)

    elif args.mode == 'interactive':
        mapper.interactive_test()

    return 0


if __name__ == '__main__':
    sys.exit(main())
