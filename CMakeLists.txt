cmake_minimum_required(VERSION 3.10)
project(ez75table VERSION 1.1.1 LANGUAGES CXX)

if (NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

find_package(Fcitx5Core REQUIRED)
find_package(Fcitx5Utils REQUIRED)
find_package(Fcitx5Config REQUIRED)
find_package(Python3 REQUIRED COMPONENTS Interpreter)

set(EZ75_MAIN_DICT "${CMAKE_BINARY_DIR}/ez75-main.ezdict")
set(EZ75_ZHUYIN_DICT "${CMAKE_BINARY_DIR}/ez75-zhuyin.ezdict")
set(EZ75_LM_FILE "${CMAKE_BINARY_DIR}/ez75-lm.ezlm")

add_custom_command(
    OUTPUT "${EZ75_MAIN_DICT}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/scripts/build_ezsynth.py"
            "${CMAKE_SOURCE_DIR}/data/ez75-chars.txt.gz"
            "${CMAKE_SOURCE_DIR}/data/ez75-lm.txt.gz"
            "${EZ75_MAIN_DICT}"
    DEPENDS
        "${CMAKE_SOURCE_DIR}/scripts/build_ezsynth.py"
        "${CMAKE_SOURCE_DIR}/data/ez75-chars.txt.gz"
        "${CMAKE_SOURCE_DIR}/data/ez75-lm.txt.gz"
    COMMENT "Synthesizing unified ez75-main.ezdict"
)

add_custom_command(
    OUTPUT "${EZ75_ZHUYIN_DICT}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/scripts/build_ezdict.py"
            "${CMAKE_SOURCE_DIR}/data/ez75-zhuyin.txt.gz"
            "${EZ75_ZHUYIN_DICT}"
    DEPENDS
        "${CMAKE_SOURCE_DIR}/scripts/build_ezdict.py"
        "${CMAKE_SOURCE_DIR}/data/ez75-zhuyin.txt.gz"
    COMMENT "Compiling ez75-zhuyin.ezdict"
)

add_custom_command(
    OUTPUT "${EZ75_LM_FILE}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/scripts/build_ezlm.py"
            "${CMAKE_SOURCE_DIR}/data/ez75-lm.txt.gz"
            "${EZ75_LM_FILE}"
    DEPENDS
        "${CMAKE_SOURCE_DIR}/scripts/build_ezlm.py"
        "${CMAKE_SOURCE_DIR}/data/ez75-lm.txt.gz"
    COMMENT "Compiling ez75-lm.ezlm"
)

add_custom_target(ez75_data ALL
    DEPENDS "${EZ75_MAIN_DICT}" "${EZ75_ZHUYIN_DICT}" "${EZ75_LM_FILE}"
)

add_library(ez75table MODULE
    src/ezdecoder.cpp
    src/ezdict.cpp
    src/ezengine.cpp
    src/ezengine_core.cpp
    src/ezlearning.cpp
    src/ezlm.cpp
    src/ezradical.cpp
    src/ezstate.cpp
)

target_include_directories(ez75table PRIVATE src)
target_link_libraries(ez75table PRIVATE
    Fcitx5::Core
    Fcitx5::Utils
    Fcitx5::Config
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

add_executable(test_dict tests/test_dict.cpp src/ezdict.cpp src/ezlearning.cpp)
target_include_directories(test_dict PRIVATE src)
target_compile_options(test_dict PRIVATE -UNDEBUG)
add_test(NAME test_dict COMMAND test_dict "${EZ75_MAIN_DICT}" "${EZ75_ZHUYIN_DICT}")

add_executable(test_lm tests/test_lm.cpp src/ezlm.cpp)
target_include_directories(test_lm PRIVATE src)
target_compile_options(test_lm PRIVATE -UNDEBUG)
add_test(NAME test_lm COMMAND test_lm "${EZ75_LM_FILE}")

add_executable(test_sentence
    tests/test_sentence.cpp
    src/ezdecoder.cpp
    src/ezdict.cpp
    src/ezengine_core.cpp
    src/ezlearning.cpp
    src/ezlm.cpp
    src/ezradical.cpp
)
target_include_directories(test_sentence PRIVATE src)
target_compile_options(test_sentence PRIVATE -UNDEBUG)
add_test(NAME test_sentence
    COMMAND test_sentence "${EZ75_MAIN_DICT}" "${EZ75_ZHUYIN_DICT}" "${EZ75_LM_FILE}"
)
