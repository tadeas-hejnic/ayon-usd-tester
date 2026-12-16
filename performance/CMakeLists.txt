add_executable(ayon_resolver_perf
    ayon_resolver_perf.cpp
)

target_compile_features(ayon_resolver_perf PRIVATE cxx_std_17)

target_link_libraries(ayon_resolver_perf
    PRIVATE
        "$<TARGET_NAME_IF_EXISTS:AyonUsdResolver>"
        "$<TARGET_NAME_IF_EXISTS:AyonResolver::DccDeps>"
)

target_include_directories(ayon_resolver_perf
    PRIVATE
        "${AYON_USD_RESOLVER_SOURCE_DIR}/src/AyonUsdResolver"
)

# Register the resolver and USD plugins explicitly so the binary can run from
# a shell without inheriting a DCC's plugin environment.
set(_ayon_resolver_perf_plugin_info [=[{
  "Plugins": [
    {
      "Info": {
        "Types": {
          "AyonUsdResolver": {
            "bases": ["ArResolver"],
            "implementsContexts": true
          }
        }
      },
      "LibraryPath": "$<TARGET_FILE:AyonUsdResolver>",
      "Name": "ayonUsdResolver",
      "Root": ".",
      "Type": "library"
    }
  ]
}
]=])
set(_ayon_resolver_perf_plugin_dir
    "${CMAKE_CURRENT_BINARY_DIR}/ayonUsdResolverPerfPlugin/$<CONFIG>")
file(GENERATE
    OUTPUT "${_ayon_resolver_perf_plugin_dir}/plugInfo.json"
    CONTENT "${_ayon_resolver_perf_plugin_info}"
)

target_compile_definitions(ayon_resolver_perf
    PRIVATE
        AYON_RESOLVER_PERF_PLUGIN_PATH="${_ayon_resolver_perf_plugin_dir}"
        AYON_RESOLVER_PERF_USD_ROOT="${USD_ROOT}"
)

set_target_properties(ayon_resolver_perf PROPERTIES
    BUILD_RPATH "$<TARGET_FILE_DIR:AyonUsdResolver>"
)
