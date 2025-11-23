#!/usr/bin/env python3

import os

from ament_index_python.packages import get_package_share_directory, get_package_share_path

from launch import LaunchDescription
from launch.substitutions import LaunchConfiguration, Command
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, GroupAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch.conditions import LaunchConfigurationEquals
from launch.conditions import IfCondition
from launch.actions.append_environment_variable import AppendEnvironmentVariable

def generate_launch_description():
    bringup_dir = get_package_share_directory('pb_rm_simulation')
    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')
    print(f"pkg_gazebo_ros: {pkg_gazebo_ros}")

    # Convert xacro → robot_description
    radar_station_description = Command(['xacro ', os.path.join(
        get_package_share_directory('pb_rm_simulation'), 'urdf', 'radar_station.xacro'
    )])

    # Create the launch configuration variables
    use_sim_time = LaunchConfiguration('use_sim_time')

    # Set Gazebo plugin path
    append_enviroment = AppendEnvironmentVariable(
        'GAZEBO_PLUGIN_PATH',
        os.path.join(os.path.join(get_package_share_directory('pb_rm_simulation'), 'meshes', 'obstacles', 'obstacle_plugin', 'lib'))
    )

    declare_use_sim_time_cmd = DeclareLaunchArgument(
        'use_sim_time',
        default_value='True',
        description='Use simulation (Gazebo) clock if true'
    )

    # Specify the actions
    gazebo_client_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(pkg_gazebo_ros, 'launch', 'gzclient.launch.py')),
    )

    # if do not specify a world, gazebo will try to download all models, which may stuck
    world_path = os.path.join(bringup_dir, 'world', 'empty_world.world')
    gazebo_server_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(pkg_gazebo_ros, 'launch', 'gzserver.launch.py')),
        launch_arguments={
            'world': world_path,
            'verbose': 'true'
        }.items(),
    )

    radar_station_state_publisher_cmd = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='radar_station_state_publisher',
        parameters=[{
            'use_sim_time': use_sim_time,
            'robot_description': radar_station_description
        }],
        remappings=[
            ('robot_description', 'radar_station_description')
        ],
        output='screen'
    )

    spawn_radar_station_cmd = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-entity', 'radar_station',
            '-topic', 'radar_station_description',
            '-x', '1.0',
            '-y', '1.0',
            '-z', '3.0',
            '-Y', '0.0'
        ],
        output='screen'
    )

    ld = LaunchDescription()

    ld.add_action(append_enviroment)

    ld.add_action(declare_use_sim_time_cmd)
    ld.add_action(gazebo_client_launch)
    ld.add_action(radar_station_state_publisher_cmd)
    ld.add_action(spawn_radar_station_cmd)
    ld.add_action(gazebo_server_launch)

    return ld