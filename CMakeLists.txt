cmake_minimum_required(VERSION 3.10)
project(ez75table VERSION 1.0.0 LANGUAGES CXX)

if (NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

find_package(Fcitx5Core REQUIRED)
find_package(Fcitx5Utils REQUIRED)
find_package(Fcitx5Config REQUIRED)
find_package(LibIMECore REQUIRED)
find_package(LibIMETable REQUIRED)

add_library(ez75table MODULE
    src/ezengine.cpp
    src/ezlearning.cpp
    src/ezradical.cpp
    src/ezstate.cpp
)

target_include_directories(ez75table PRIVATE src)
target_link_libraries(ez75table PRIVATE
    Fcitx5::Core
    Fcitx5::Utils
    Fcitx5::Config
    LibIME::Core
    LibIME::Table
)

target_compile_definitions(ez75table PRIVATE
    FCITX_INSTALL_PKGDATADIR="/usr/share/fcitx5"
)

set_target_properties(ez75table PROPERTIES
    PREFIX ""
    OUTPUT_NAME "ez75table"
    CXX_VISIBILITY_PRESET hidden
    VISIBILITY_INLINES_HIDDEN ON
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}"
)

enable_testing()
add_executable(test_learning tests/test_learning.cpp src/ezlearning.cpp)
target_include_directories(test_learning PRIVATE src)
target_compile_options(test_learning PRIVATE -UNDEBUG)
add_test(NAME test_learning COMMAND test_learning)

add_executable(test_radical tests/test_radical.cpp src/ezradical.cpp)
target_include_directories(test_radical PRIVATE src)
target_compile_options(test_radical PRIVATE -UNDEBUG)
add_test(NAME test_radical COMMAND test_radical)
