if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR
   AND NOT DEFINED AYON_USD_TESTER_PERFORMANCE_INCLUDED)
    set(AYON_USD_TESTER_PERFORMANCE_INCLUDED TRUE)
    set(AYON_USD_RESOLVER_SOURCE_DIR "${CMAKE_SOURCE_DIR}" CACHE PATH
        "Resolver source directory used by the standalone tester" FORCE)
    if(NOT DEFINED AYON_USD_TESTER_ENABLE_SDF_ARGS)
        set(AYON_USD_TESTER_ENABLE_SDF_ARGS ON CACHE BOOL
            "Enable resolver SDF format argument stripping for benchmark builds")
    endif()
    if(AYON_USD_TESTER_ENABLE_SDF_ARGS)
        add_compile_definitions(MACRO_REMOVE_SDF_FORMAT_ARGS=1)
    endif()

    # Add the tester during the top-level project() hook. Its CMake target
    # links use generator expressions, so resolver targets declared later in
    # the resolver's CMakeLists are resolved at generate time.
    add_subdirectory(
        "${AYON_USD_TESTER_SOURCE_DIR}/performance"
        "${CMAKE_BINARY_DIR}/ayon_usd_tester_performance"
    )
endif()
