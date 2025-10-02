#!/usr/bin/env python3
"""控制系统Launch文件"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch.conditions import UnlessCondition
from launch_ros.actions import Node

def generate_launch_description():
    sim_arg = DeclareLaunchArgument(
        'sim', default_value='false',
        description='Use simulation mode'
    )
    
    sim = LaunchConfiguration('sim')
    
    dofbot_driver_node = Node(
        package='chess_control',
        executable='dofbot_driver_node',
        name='dofbot_driver',
        parameters=[{'simulation': sim}],
        condition=UnlessCondition(sim),
        output='screen'
    )
    
    arm_controller_node = Node(
        package='chess_control',
        executable='arm_controller_node',
        name='arm_controller',
        parameters=[{'simulation': sim}],
        output='screen'
    )
    
    return LaunchDescription([
        sim_arg,
        dofbot_driver_node,
        arm_controller_node,
    ])
