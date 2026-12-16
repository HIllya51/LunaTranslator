
include(FetchContent)
set(BASS_MODULE_URLS
    "bass,https://www.un4seen.com/files/bass24.zip"
    "bass_spx,https://www.un4seen.com/files/z/2/bass_spx24.zip"
    "bass_aac,https://www.un4seen.com/files/z/2/bass_aac24.zip"
    "bassopus,https://www.un4seen.com/files/bassopus24.zip"
    "bassenc,https://www.un4seen.com/files/bassenc24.zip"
    "bassenc_mp3,https://www.un4seen.com/files/bassenc_mp324.zip"
    "bassenc_opus,https://www.un4seen.com/files/bassenc_opus24.zip"
)
# arm64: libs and dlls come from the separate bass24-arm64.zip (headers still come from each module's zip).
# It has no bass_spx/bass_aac; those plugins are loaded on demand by BASS_PluginLoad, so their absence affects nothing else.
set(BASS_ARM64_UNAVAILABLE bass_spx bass_aac)

foreach(item ${BASS_MODULE_URLS})
    string(REPLACE "," " " item_list "${item}")
    separate_arguments(item_list)
    list(GET item_list 0 module)
    list(GET item_list 1 url)
    if(platform STREQUAL "arm64" AND module IN_LIST BASS_ARM64_UNAVAILABLE)
        continue()
    endif()
    FetchContent_Declare(${module}24
        URL ${url}
        DOWNLOAD_EXTRACT_TIMESTAMP true
    )
    list(APPEND BASS_DECLARE_LIST ${module}24)
    list(APPEND BASS_MODULES ${module})
endforeach()

FetchContent_MakeAvailable(${BASS_DECLARE_LIST})

if(platform STREQUAL "arm64")
    FetchContent_Declare(bass24arm64
        URL https://www.un4seen.com/files/bass24-arm64.zip
        DOWNLOAD_EXTRACT_TIMESTAMP true
    )
    FetchContent_MakeAvailable(bass24arm64)
endif()

add_library(libbass INTERFACE)

foreach(module ${BASS_MODULES}) 
    if(platform STREQUAL "arm64")
        set(module_lib "${bass24arm64_SOURCE_DIR}/c/arm64/${module}.lib")
        set(module_dll "${bass24arm64_SOURCE_DIR}/arm64/${module}.dll")
    elseif(${CMAKE_SIZEOF_VOID_P} EQUAL 8)
        set(module_lib "${${module}24_SOURCE_DIR}/c/x64/${module}.lib")
        set(module_dll "${${module}24_SOURCE_DIR}/x64/${module}.dll")
    else()
        set(module_lib "${${module}24_SOURCE_DIR}/c/${module}.lib")
        set(module_dll "${${module}24_SOURCE_DIR}/${module}.dll")
    endif()
    target_include_directories(libbass 
        INTERFACE ${${module}24_SOURCE_DIR}/c
    )
    target_link_libraries(libbass 
        INTERFACE ${module_lib}
    )
    target_link_options(libbass INTERFACE "/DELAYLOAD:${module}.dll")
    add_custom_target(copy_${module}_dll
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${module_dll}"
            "${CMAKE_FINAL_OUTPUT_DIRECTORY}/${module}.dll"
    )
    add_dependencies(libbass copy_${module}_dll)
endforeach()
