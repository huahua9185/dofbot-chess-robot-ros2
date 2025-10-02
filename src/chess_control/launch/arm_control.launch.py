"""
Arm Control Launch File for ROS 2
启动完整的机械臂控制系统（驱动+控制器）
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    """生成launch描述"""

    # 声明launch参数
    sim_arg = DeclareLaunchArgument(
        'sim',
        default_value='false',
        description='Run in simulation mode'
    )

    serial_port_arg = DeclareLaunchArgument(
        'serial_port',
        default_value='/dev/ttyUSB0',
        description='Serial port for DOFBOT arm'
    )

    # 获取参数值
    sim = LaunchConfiguration('sim')
    serial_port = LaunchConfiguration('serial_port')

    # 定义节点
    nodes = [
        # DOFBOT驱动节点
        Node(
            package='chess_control',
            executable='dofbot_driver_node',
            name='dofbot_driver_node',
            namespace='chess_control',
            parameters=[{
                'simulation_mode': sim,
                'serial_port': serial_port,
            }],
            output='screen'
        ),

        # 机械臂控制器节点
        Node(
            package='chess_control',
            executable='arm_controller_node',
            name='arm_controller_node',
            namespace='chess_control',
            parameters=[{
                'simulation_mode': sim,
            }],
            output='screen'
        ),
    ]

    return LaunchDescription([
        sim_arg,
        serial_port_arg,
    ] + nodes)
