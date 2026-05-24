cmake_minimum_required(VERSION 3.21)
project(ez75-fcitx5 VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(Fcitx5Core REQUIRED)
find_package(Fcitx5Config REQUIRED)
find_package(LibIMECore REQUIRED)
find_package(LibIMETable REQUIRED)

if (NOT DEFINED FCITX_INSTALL_PKGDATADIR)
    set(FCITX_INSTALL_PKGDATADIR "${CMAKE_INSTALL_FULL_DATADIR}/fcitx5")
endif()
if (NOT DEFINED FCITX_INSTALL_LIBDIR)
    set(FCITX_INSTALL_LIBDIR "${CMAKE_INSTALL_FULL_LIBDIR}")
endif()

add_library(ez75table MODULE
    src/ezstate.cpp
    src/ezengine.cpp
)

target_link_libraries(ez75table PRIVATE
    Fcitx5::Core
    Fcitx5::Config
    LibIME::Core
    LibIME::Table
)

target_compile_definitions(ez75table PRIVATE
    FCITX_INSTALL_PKGDATADIR="${FCITX_INSTALL_PKGDATADIR}"
)

target_include_directories(ez75table PRIVATE src)

set_target_properties(ez75table PROPERTIES
    PREFIX ""
    OUTPUT_NAME "ez75table"
)

install(TARGETS ez75table
    DESTINATION "${FCITX_INSTALL_LIBDIR}/fcitx5"
)

configure_file(
    ez-addon.conf.in
    ez-addon.conf
    @ONLY
)
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/ez-addon.conf"
    DESTINATION "${FCITX_INSTALL_PKGDATADIR}/addon"
    RENAME "ez75table.conf"
)
install(FILES "ez75.conf"
    DESTINATION "${FCITX_INSTALL_PKGDATADIR}/inputmethod"
)
