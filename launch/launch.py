from pathlib import Path

from ament_index_python.packages import get_package_share_path
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    driver_launch = get_package_share_path("unitree_lidar_ros2") / "launch.py"
    rviz_config = Path(__file__).resolve().parent.parent / "rviz" / "unitree_lidar.rviz"

    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        arguments=["-d", str(rviz_config)],
        output="screen",
    )

    return LaunchDescription(
        [
            IncludeLaunchDescription(PythonLaunchDescriptionSource(str(driver_launch))),
            TimerAction(period=5.0, actions=[rviz_node]),
        ]
    )
