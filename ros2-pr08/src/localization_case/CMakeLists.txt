cmake_minimum_required(VERSION 3.8)
project(localization_case)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch config
  DESTINATION share/${PROJECT_NAME})

install(PROGRAMS scripts/measure_localization.py
  DESTINATION lib/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(test_measure test/test_measure.py)
  ament_add_pytest_test(test_amcl_config test/test_amcl_config.py)
endif()

ament_package()
