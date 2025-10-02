#!/usr/bin/env python3
"""
国际象棋机器人主Launch文件
启动所有必要的节点
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node, PushRosNamespace
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    """生成Launch描述"""
    
    # 声明launch参数
    sim_arg = DeclareLaunchArgument(
        'sim',
        default_value='false',
        description='Use simulation mode (true/false)'
    )
    
    difficulty_arg = DeclareLaunchArgument(
        'difficulty',
        default_value='medium',
        description='AI difficulty level: beginner, easy, medium, hard, expert'
    )
    
    camera_device_arg = DeclareLaunchArgument(
        'camera_device',
        default_value='0',
        description='Camera device ID'
    )
    
    detection_method_arg = DeclareLaunchArgument(
        'detection_method',
        default_value='aruco',
        description='Board detection method: edge or aruco'
    )
    
    # 获取配置
    sim = LaunchConfiguration('sim')
    difficulty = LaunchConfiguration('difficulty')
    camera_device = LaunchConfiguration('camera_device')
    detection_method = LaunchConfiguration('detection_method')
    
    # 视觉节点
    camera_node = Node(
        package='chess_vision',
        executable='camera_node',
        name='camera',
        parameters=[{
            'camera_device': camera_device,
            'frame_rate': 30,
            'image_width': 640,
            'image_height': 480
        }],
        output='screen'
    )
    
    board_detector_node = Node(
        package='chess_vision',
        executable='board_detector_node',
        name='board_detector',
        parameters=[{
            'detection_method': detection_method
        }],
        output='screen'
    )
    
    piece_classifier_node = Node(
        package='chess_vision',
        executable='piece_classifier_node',
        name='piece_classifier',
        parameters=[{
            'classifier_method': 'tflite'
        }],
        output='screen'
    )
    
    # AI引擎节点
    stockfish_node = Node(
        package='chess_engine',
        executable='stockfish_node',
        name='stockfish',
        parameters=[{
            'difficulty': difficulty,
            'stockfish_path': '/usr/games/stockfish'
        }],
        output='screen'
    )
    
    # 控制节点 (实物模式)
    dofbot_driver_node = Node(
        package='chess_control',
        executable='dofbot_driver_node',
        name='dofbot_driver',
        parameters=[{
            'simulation': sim
        }],
        condition=UnlessCondition(sim),
        output='screen'
    )
    
    arm_controller_node = Node(
        package='chess_control',
        executable='arm_controller_node',
        name='arm_controller',
        parameters=[{
            'simulation': sim
        }],
        output='screen'
    )
    
    # 游戏管理器节点
    game_manager_node = Node(
        package='chess_coordinator',
        executable='game_manager_node',
        name='game_manager',
        parameters=[{
            'simulation': sim
        }],
        output='screen'
    )
    
    return LaunchDescription([
        # 参数声明
        sim_arg,
        difficulty_arg,
        camera_device_arg,
        detection_method_arg,
        
        # 节点启动
        camera_node,
        board_detector_node,
        piece_classifier_node,
        stockfish_node,
        dofbot_driver_node,
        arm_controller_node,
        game_manager_node,
    ])
