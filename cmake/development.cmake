# Optional native clients. They consume the production core and serializers.
if(BUILD_TESTING OR MCR_BUILD_REPLAY_TOOLS)
    add_library(mcr_house_cli STATIC tools/house_search/image_input.cpp tools/house_search/run_io.cpp)
    target_include_directories(mcr_house_cli PUBLIC tools/house_search)
    target_link_libraries(mcr_house_cli PUBLIC mcr_house_format)
    add_executable(mcr_house_search tools/house_search/main.cpp)
    target_include_directories(mcr_house_search SYSTEM PRIVATE third_party/picojson)
    target_link_libraries(mcr_house_search PRIVATE mcr_house_cli)

    add_executable(mcr_house_render tools/house_render/main.cpp tools/house_render/dump.cpp)
    target_include_directories(mcr_house_render SYSTEM PRIVATE third_party/picojson)
    target_include_directories(mcr_house_render PRIVATE src/house)
    target_link_libraries(mcr_house_render PRIVATE mcr_house_cli mcr_house_render_core)
endif()

# General exact A0/A1/A2 inference is a separate model, needed for the demo and tests.
if(BUILD_TESTING OR MCR_BUILD_RECONSTRUCT)
    add_library(mcr
        src/math/rational.cpp
        src/geometry/aabb.cpp
        src/grid/grid.cpp
        src/grid/traversal.cpp
        src/camera/pinhole.cpp
        src/model/a0.cpp
        src/model/a1.cpp
        src/model/a2.cpp
        src/render/a0.cpp
        src/render/a1.cpp
        src/render/a2.cpp
        src/inference/constraint.cpp
        src/inference/automaton.cpp
        src/inference/a1_constraint.cpp
        src/inference/a1_problem.cpp
        src/inference/a1_gac.cpp
        src/inference/a1_feasibility.cpp
        src/inference/a1_support_query.cpp
        src/inference/a1_supports.cpp
        src/inference/a2_problem.cpp
        src/inference/a2_solver.cpp
        src/inference/gac.cpp
        src/inference/a0_solver.cpp)
    target_include_directories(mcr PUBLIC include)
    target_compile_features(mcr PUBLIC cxx_std_23)
    if(MSVC)
        target_compile_options(mcr PRIVATE /W4 /permissive-)
    else()
        target_compile_options(mcr PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow)
    endif()
    if(MCR_ENABLE_SANITIZERS)
        target_compile_options(mcr PUBLIC -fsanitize=address,undefined -fno-omit-frame-pointer)
        target_link_options(mcr PUBLIC -fsanitize=address,undefined)
    endif()
endif()

if(MCR_BUILD_RECONSTRUCT)
    add_executable(mcr_reconstruct tools/png_demo/main.cpp tools/png_demo/input.cpp tools/png_demo/reconstruct.cpp)
    target_include_directories(mcr_reconstruct SYSTEM PRIVATE third_party/picojson)
    target_link_libraries(mcr_reconstruct PRIVATE mcr mcr_png)
    add_executable(mcr_reconstruct_observations tools/png_demo/observations.cpp tools/png_demo/input.cpp tools/png_demo/reconstruct.cpp)
    target_include_directories(mcr_reconstruct_observations SYSTEM PRIVATE third_party/picojson)
    target_link_libraries(mcr_reconstruct_observations PRIVATE mcr mcr_png)
    if(MSVC)
        target_compile_options(mcr_reconstruct PRIVATE /W4 /permissive-)
        target_compile_options(mcr_reconstruct_observations PRIVATE /W4 /permissive-)
    else()
        target_compile_options(mcr_reconstruct PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow)
        target_compile_options(mcr_reconstruct_observations PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow)
    endif()
endif()

if(BUILD_TESTING)
    add_library(mcr_experiments src/experiments/cameras.cpp src/experiments/a0.cpp src/experiments/a1.cpp)
    target_link_libraries(mcr_experiments PUBLIC mcr)
    add_executable(mcr_a1_benchmark tools/benchmarks/a1.cpp)
    target_link_libraries(mcr_a1_benchmark PRIVATE mcr_experiments)
    target_compile_definitions(mcr_a1_benchmark PRIVATE
        MCR_COMPILER="${CMAKE_CXX_COMPILER_ID}-${CMAKE_CXX_COMPILER_VERSION}"
        MCR_BUILD_TYPE="$<CONFIG>")
endif()
