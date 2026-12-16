cmake_minimum_required(VERSION 3.20)

project(AyonUsdTester LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

include(ExternalProject)

option(AYON_USD_TESTER_ENABLE_SDF_ARGS
    "Enable resolver SDF format argument stripping for benchmark builds"
    ON)

set(AYON_USD_RESOLVER_SOURCE_DIR "" CACHE PATH
    "Path to the AYON USD Resolver checkout used to build the benchmark")
if(NOT AYON_USD_RESOLVER_SOURCE_DIR)
    message(FATAL_ERROR
        "Set AYON_USD_RESOLVER_SOURCE_DIR to an AYON USD Resolver checkout")
endif()

get_filename_component(AYON_USD_RESOLVER_SOURCE_DIR
    "${AYON_USD_RESOLVER_SOURCE_DIR}" ABSOLUTE)
if(NOT EXISTS "${AYON_USD_RESOLVER_SOURCE_DIR}/CMakeLists.txt")
    message(FATAL_ERROR
        "AYON_USD_RESOLVER_SOURCE_DIR is not a resolver checkout: "
        "${AYON_USD_RESOLVER_SOURCE_DIR}")
endif()
if("${AYON_USD_RESOLVER_SOURCE_DIR}" STREQUAL "${CMAKE_SOURCE_DIR}")
    message(FATAL_ERROR
        "AYON_USD_RESOLVER_SOURCE_DIR must point outside the tester checkout")
endif()

if(NOT USD_ROOT)
    message(FATAL_ERROR "Set USD_ROOT to the USD SDK used by the resolver")
endif()

# The resolver project assumes it is the top-level CMake source directory and
# uses that value to locate its submodules. Configure it as a separate build,
# then add this repository's target through performance/append.cmake. All
# generated files stay in this tester build directory; the resolver checkout
# is used as a read-only source tree.
ExternalProject_Add(ayon_usd_resolver_build
    SOURCE_DIR "${AYON_USD_RESOLVER_SOURCE_DIR}"
    BINARY_DIR "${CMAKE_BINARY_DIR}/resolver-build"
    UPDATE_COMMAND ""
    BUILD_ALWAYS TRUE
    CONFIGURE_COMMAND
        "${CMAKE_COMMAND}" -S "${AYON_USD_RESOLVER_SOURCE_DIR}"
        -B "${CMAKE_BINARY_DIR}/resolver-build"
        "-DUSD_ROOT:PATH=${USD_ROOT}"
        "-DCMAKE_BUILD_TYPE:STRING=${CMAKE_BUILD_TYPE}"
        "-DCMAKE_PROJECT_INCLUDE:FILEPATH=${CMAKE_CURRENT_SOURCE_DIR}/performance/append.cmake"
        "-DAYON_USD_TESTER_SOURCE_DIR:PATH=${CMAKE_CURRENT_SOURCE_DIR}"
        "-DAYON_USD_TESTER_ENABLE_SDF_ARGS:BOOL=${AYON_USD_TESTER_ENABLE_SDF_ARGS}"
        "-DAYON_USD_RESOLVER_BUILD_PERF_BENCHMARK:BOOL=OFF"
    BUILD_COMMAND
        "${CMAKE_COMMAND}" --build "${CMAKE_BINARY_DIR}/resolver-build"
        --target ayon_resolver_perf --config "$<CONFIG>"
    INSTALL_COMMAND ""
    BUILD_BYPRODUCTS
        "${CMAKE_BINARY_DIR}/resolver-build/ayon_usd_tester_performance/ayon_resolver_perf"
)

add_custom_target(ayon_resolver_perf ALL)
add_dependencies(ayon_resolver_perf ayon_usd_resolver_build)
