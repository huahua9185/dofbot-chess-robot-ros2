"""
DOFBOT Driver Launch File for ROS 2
启动DOFBOT机械臂底层驱动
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

    # DOFBOT驱动节点
    driver_node = Node(
        package='chess_control',
        executable='dofbot_driver_node',
        name='dofbot_driver_node',
        namespace='chess_control',
        parameters=[{
            'simulation_mode': sim,
            'serial_port': serial_port,
        }],
        output='screen'
    )

    return LaunchDescription([
        sim_arg,
        serial_port_arg,
        driver_node,
    ])
