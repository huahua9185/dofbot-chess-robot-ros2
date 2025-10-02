#!/usr/bin/env python3
"""视觉系统Launch文件"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description():
    camera_device_arg = DeclareLaunchArgument(
        'camera_device', default_value='0',
        description='Camera device ID'
    )
    
    detection_method_arg = DeclareLaunchArgument(
        'detection_method', default_value='aruco',
        description='Board detection method: edge or aruco'
    )
    
    camera_node = Node(
        package='chess_vision',
        executable='camera_node',
        name='camera',
        parameters=[{
            'camera_device': LaunchConfiguration('camera_device'),
            'frame_rate': 30
        }],
        output='screen'
    )
    
    board_detector_node = Node(
        package='chess_vision',
        executable='board_detector_node',
        name='board_detector',
        parameters=[{
            'detection_method': LaunchConfiguration('detection_method')
        }],
        output='screen'
    )
    
    piece_classifier_node = Node(
        package='chess_vision',
        executable='piece_classifier_node',
        name='piece_classifier',
        output='screen'
    )
    
    return LaunchDescription([
        camera_device_arg,
        detection_method_arg,
        camera_node,
        board_detector_node,
        piece_classifier_node,
    ])
