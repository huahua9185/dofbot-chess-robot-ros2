cmake_minimum_required(VERSION 3.8)
project(chess_msgs)

# Default to C++14
if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 14)
endif()

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# Find dependencies
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(action_msgs REQUIRED)

# Generate interfaces
rosidl_generate_interfaces(${PROJECT_NAME}
  # Messages
  "msg/BoardState.msg"
  "msg/ChessMove.msg"
  "msg/PiecePosition.msg"
  "msg/GameStatus.msg"
  # Services
  "srv/GetBoardState.srv"
  "srv/CalculateMove.srv"
  "srv/MoveToPosition.srv"
  "srv/CalibrateBoard.srv"
  # Actions
  "action/PickAndPlace.action"
  "action/ExecuteMove.action"
  DEPENDENCIES
    std_msgs
    geometry_msgs
    sensor_msgs
    action_msgs
)

ament_package()
