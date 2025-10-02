"""
Game Manager Launch File for ROS 2
启动游戏管理器节点
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    """生成launch描述"""

    # 声明launch参数
    human_color_arg = DeclareLaunchArgument(
        'human_color',
        default_value='white',
        description='Human player color: white or black'
    )

    auto_start_arg = DeclareLaunchArgument(
        'auto_start',
        default_value='false',
        description='Automatically start game on launch'
    )

    # 获取参数值
    human_color = LaunchConfiguration('human_color')
    auto_start = LaunchConfiguration('auto_start')

    # 游戏管理器节点
    game_manager_node = Node(
        package='chess_coordinator',
        executable='game_manager_node',
        name='game_manager_node',
        namespace='chess_coordinator',
        parameters=[{
            'human_color': human_color,
            'auto_start': auto_start,
        }],
        output='screen'
    )

    return LaunchDescription([
        human_color_arg,
        auto_start_arg,
        game_manager_node,
    ])
