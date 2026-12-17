cmake_minimum_required(VERSION 3.16)
project(yuanlink_client LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 REQUIRED COMPONENTS Widgets Network)

add_executable(yuanlink-client
    main.cpp
    mainwindow.cpp
    mainwindow.h
    controlledhost.cpp
    controlledhost.h
)

target_link_libraries(yuanlink-client PRIVATE Qt6::Widgets Qt6::Network)
