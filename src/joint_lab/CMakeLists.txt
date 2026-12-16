cmake_minimum_required(VERSION 3.8)
project(joint_lab)
find_package(ament_cmake REQUIRED)

# Leave headless and walking builds available without the Fortress GUI SDK.
find_package(PkgConfig QUIET)
if(PkgConfig_FOUND)
  pkg_check_modules(FORTRESS QUIET IMPORTED_TARGET
    ignition-gui6 ignition-transport11 ignition-plugin1-register)
endif()
if(FORTRESS_FOUND)
  find_package(Qt5 REQUIRED COMPONENTS Core)
  qt5_add_resources(controls gui/WheelKeys.qrc)
  add_library(WheelKeys SHARED gui/WheelKeys.cc ${controls})
  target_link_libraries(WheelKeys PRIVATE PkgConfig::FORTRESS Qt5::Core)
  install(TARGETS WheelKeys LIBRARY DESTINATION lib)
else()
  message(STATUS "Fortress GUI development files missing, use browser controls")
endif()

install(DIRECTORY urdf config launch DESTINATION share/${PROJECT_NAME})
ament_package()
