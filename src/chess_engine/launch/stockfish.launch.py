"""
Stockfish Engine Launch File for ROS 2
启动Stockfish AI引擎
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    """生成launch描述"""

    # 声明launch参数
    difficulty_arg = DeclareLaunchArgument(
        'difficulty',
        default_value='medium',
        description='AI difficulty: beginner, easy, medium, hard, expert'
    )

    engine_path_arg = DeclareLaunchArgument(
        'engine_path',
        default_value='/usr/games/stockfish',
        description='Path to Stockfish executable'
    )

    skill_level_arg = DeclareLaunchArgument(
        'skill_level',
        default_value='10',
        description='Stockfish skill level (0-20)'
    )

    time_limit_arg = DeclareLaunchArgument(
        'time_limit',
        default_value='2.0',
        description='Time limit for move calculation in seconds'
    )

    # 获取参数值
    difficulty = LaunchConfiguration('difficulty')
    engine_path = LaunchConfiguration('engine_path')
    skill_level = LaunchConfiguration('skill_level')
    time_limit = LaunchConfiguration('time_limit')

    # Stockfish节点
    stockfish_node = Node(
        package='chess_engine',
        executable='stockfish_node',
        name='stockfish_node',
        namespace='chess_engine',
        parameters=[{
            'difficulty': difficulty,
            'engine_path': engine_path,
            'skill_level': skill_level,
            'time_limit': time_limit,
        }],
        output='screen'
    )

    return LaunchDescription([
        difficulty_arg,
        engine_path_arg,
        skill_level_arg,
        time_limit_arg,
        stockfish_node,
    ])
