"""
Camera Node Launch File for ROS 2
单独启动摄像头节点用于测试
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    """生成launch描述"""

    # 声明launch参数
    camera_device_arg = DeclareLaunchArgument(
        'camera_device',
        default_value='0',
        description='Camera device ID (e.g., 0 for /dev/video0)'
    )

    frame_rate_arg = DeclareLaunchArgument(
        'frame_rate',
        default_value='30',
        description='Camera frame rate in FPS'
    )

    # 获取参数值
    camera_device = LaunchConfiguration('camera_device')
    frame_rate = LaunchConfiguration('frame_rate')

    # 摄像头节点
    camera_node = Node(
        package='chess_vision',
        executable='camera_node',
        name='camera_node',
        namespace='chess_vision',
        parameters=[{
            'camera_device': camera_device,
            'frame_rate': frame_rate,
        }],
        output='screen'
    )

    return LaunchDescription([
        camera_device_arg,
        frame_rate_arg,
        camera_node,
    ])
