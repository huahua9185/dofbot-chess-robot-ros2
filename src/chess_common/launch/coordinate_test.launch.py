"""
Coordinate Transformer Test Launch File for ROS 2
测试坐标转换功能
"""

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    """生成launch描述"""

    # 坐标转换测试节点
    test_node = Node(
        package='chess_common',
        executable='test_node',
        name='coordinate_test_node',
        namespace='chess_common',
        output='screen'
    )

    return LaunchDescription([
        test_node,
    ])
