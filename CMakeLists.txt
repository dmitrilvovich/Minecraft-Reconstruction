cmake_minimum_required(VERSION 3.20)
project(mcr VERSION 0.1.0 LANGUAGES CXX)

include(CTest)
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(MCR_ENABLE_SANITIZERS "Enable AddressSanitizer and UndefinedBehaviorSanitizer" OFF)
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
    if(MSVC)
        message(FATAL_ERROR "Use GCC or Clang for the sanitizer preset")
    endif()
    target_compile_options(mcr PUBLIC -fsanitize=address,undefined -fno-omit-frame-pointer)
    target_link_options(mcr PUBLIC -fsanitize=address,undefined)
endif()

# The calibrated house solver is independent of the A0/A1/A2 library and all I/O.
add_library(mcr_house STATIC src/house/image_factors.cpp src/house/problem.cpp src/house/search.cpp apps/house_scale/kernel.cpp)
target_include_directories(mcr_house PUBLIC include)
target_compile_features(mcr_house PUBLIC cxx_std_23)
if(MSVC)
    target_compile_options(mcr_house PRIVATE /W4 /permissive-)
else()
    target_compile_options(mcr_house PRIVATE -Wall -Wextra -Wpedantic)
endif()
if(MCR_ENABLE_SANITIZERS)
    target_compile_options(mcr_house PUBLIC -fsanitize=address,undefined -fno-omit-frame-pointer)
    target_link_options(mcr_house PUBLIC -fsanitize=address,undefined)
endif()
if(EMSCRIPTEN)
    target_compile_options(mcr_house PUBLIC -fexceptions)
    target_link_options(mcr_house PUBLIC -fexceptions)
endif()
add_library(mcr_house_cli STATIC apps/house_search/image_input.cpp apps/house_search/run_io.cpp)
target_include_directories(mcr_house_cli SYSTEM PRIVATE third_party/picojson)
target_include_directories(mcr_house_cli PUBLIC apps/house_search)
target_link_libraries(mcr_house_cli PUBLIC mcr_house)
add_executable(mcr_house_search apps/house_search/main.cpp)
target_include_directories(mcr_house_search SYSTEM PRIVATE third_party/picojson)
target_link_libraries(mcr_house_search PRIVATE mcr_house_cli)

option(MCR_BUILD_RECONSTRUCT "Build the small PNG-to-scene command-line application" ON)
add_library(mcr_png STATIC third_party/lodepng/lodepng.cpp)
target_include_directories(mcr_png SYSTEM PUBLIC third_party/lodepng)
# Both the existing demo and the house renderer decode memory buffers.
target_compile_definitions(mcr_png PUBLIC LODEPNG_NO_COMPILE_DISK)
add_library(mcr_house_render_core STATIC src/house/camera.cpp src/house/board.cpp src/house/assets.cpp
    src/house/appearance.cpp src/house/calibration.cpp apps/faces/filter.cpp)
target_link_libraries(mcr_house_render_core PUBLIC mcr_house PRIVATE mcr_png)
target_include_directories(mcr_house_render_core SYSTEM PRIVATE third_party/picojson)
if(MSVC)
    target_compile_options(mcr_house_render_core PRIVATE /W4 /fp:strict)
else()
    target_compile_options(mcr_house_render_core PRIVATE -Wall -Wextra -Wpedantic -ffp-contract=off)
endif()
# Memory-only capture, diagnostics and structure encoding also build with -sFILESYSTEM=0.
set_source_files_properties(third_party/puff/puff.c PROPERTIES LANGUAGE CXX)
add_library(mcr_house_pipeline STATIC src/house/capture.cpp src/house/witness.cpp src/house/structure.cpp third_party/puff/puff.c)
target_include_directories(mcr_house_pipeline PRIVATE third_party/puff)
target_link_libraries(mcr_house_pipeline PUBLIC mcr_house_render_core PRIVATE mcr_png)
if(NOT EMSCRIPTEN)
    add_library(mcr_house_host STATIC apps/house_native/evidence.cpp apps/house_native/export.cpp)
    target_include_directories(mcr_house_host PUBLIC apps/house_native src/house)
    target_include_directories(mcr_house_host SYSTEM PUBLIC third_party/picojson)
    target_link_libraries(mcr_house_host PUBLIC mcr_house_pipeline mcr_house_cli)
    add_executable(mcr_house_native apps/house_native/main.cpp)
    target_link_libraries(mcr_house_native PRIVATE mcr_house_host)
endif()
add_executable(mcr_house_render apps/house_render/main.cpp apps/house_render/dump.cpp)
target_include_directories(mcr_house_render SYSTEM PRIVATE third_party/picojson)
target_include_directories(mcr_house_render PRIVATE src/house)
target_link_libraries(mcr_house_render PRIVATE mcr_house_cli mcr_house_render_core)
if(MCR_BUILD_RECONSTRUCT)
    add_executable(mcr_reconstruct apps/reconstruct/main.cpp apps/reconstruct/input.cpp apps/reconstruct/reconstruct.cpp)
    target_include_directories(mcr_reconstruct SYSTEM PRIVATE third_party/picojson)
    target_link_libraries(mcr_reconstruct PRIVATE mcr mcr_png)
    add_executable(mcr_reconstruct_observations apps/reconstruct/observations.cpp apps/reconstruct/input.cpp apps/reconstruct/reconstruct.cpp)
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

add_library(mcr_experiments src/experiments/cameras.cpp src/experiments/a0.cpp src/experiments/a1.cpp)
target_link_libraries(mcr_experiments PUBLIC mcr)
add_executable(mcr_a0_benchmark experiments/a0_benchmark.cpp)
target_link_libraries(mcr_a0_benchmark PRIVATE mcr_experiments)
target_compile_definitions(mcr_a0_benchmark PRIVATE
    MCR_COMPILER="${CMAKE_CXX_COMPILER_ID}-${CMAKE_CXX_COMPILER_VERSION}"
    MCR_BUILD_TYPE="$<CONFIG>")
add_executable(mcr_a1_benchmark experiments/a1_benchmark.cpp)
target_link_libraries(mcr_a1_benchmark PRIVATE mcr_experiments)
add_executable(mcr_a2_scaling experiments/a2_scaling.cpp)
target_link_libraries(mcr_a2_scaling PRIVATE mcr_experiments)
target_compile_definitions(mcr_a1_benchmark PRIVATE
    MCR_COMPILER="${CMAKE_CXX_COMPILER_ID}-${CMAKE_CXX_COMPILER_VERSION}"
    MCR_BUILD_TYPE="$<CONFIG>")

if(BUILD_TESTING)
    add_executable(house_pipeline_tests tests/house_native/core.cpp)
    target_link_libraries(house_pipeline_tests PRIVATE mcr_house_pipeline mcr_png)
    add_test(NAME house_pipeline_tests COMMAND house_pipeline_tests)
    if(NOT EMSCRIPTEN)
        add_executable(house_seal_tests tests/house_native/seals.cpp)
        target_link_libraries(house_seal_tests PRIVATE mcr_house_host)
        add_test(NAME house_seal_tests COMMAND house_seal_tests "${CMAKE_CURRENT_BINARY_DIR}/temporary-seal-test")
    endif()
    add_executable(house_render_tests tests/house_render/core.cpp)
    target_include_directories(house_render_tests PRIVATE src/house)
    target_link_libraries(house_render_tests PRIVATE mcr_house_render_core mcr_png)
    add_test(NAME house_render_tests COMMAND house_render_tests)
    set(MCR_HOUSE_TEST_EMBED "" CACHE PATH "Optional test-only directory containing embedded Java assets.inc")
    if(MCR_HOUSE_TEST_EMBED)
        add_executable(house_render_portable tests/house_render/portable.cpp)
        target_include_directories(house_render_portable PRIVATE src/house "${MCR_HOUSE_TEST_EMBED}")
        target_link_libraries(house_render_portable PRIVATE mcr_house_render_core)
        add_test(NAME house_render_portable COMMAND house_render_portable)
    endif()
    add_executable(house_search_tests tests/house_search/core.cpp)
    target_link_libraries(house_search_tests PRIVATE mcr_house)
    add_test(NAME house_search_tests COMMAND house_search_tests)
    add_executable(house_factor_tests tests/house_factors/core.cpp)
    target_link_libraries(house_factor_tests PRIVATE mcr_house)
    add_test(NAME house_factor_tests COMMAND house_factor_tests)
    add_test(NAME house_factor_cli COMMAND "${CMAKE_COMMAND}" "-DCLI=$<TARGET_FILE:mcr_house_search>"
        "-DDATA=${CMAKE_CURRENT_SOURCE_DIR}/tests/house_factors/smoke"
        "-DWORK=${CMAKE_CURRENT_BINARY_DIR}/house-factor-smoke" -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/house_factors/cli.cmake")
    if(MCR_BUILD_RECONSTRUCT)
        find_package(Python3 3.10 COMPONENTS Interpreter REQUIRED)
        add_test(NAME png_reconstruct_e2e COMMAND "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/png_demo/end_to_end.py"
            --binary "$<TARGET_FILE:mcr_reconstruct>"
            --examples "${CMAKE_CURRENT_SOURCE_DIR}/examples/a2-png"
            --evidence "${CMAKE_CURRENT_BINARY_DIR}/png-demo-validation.json")
        set_tests_properties(png_reconstruct_e2e PROPERTIES LABELS "png-demo" TIMEOUT 120)
        add_test(NAME minecraft_capture_compatibility COMMAND "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/capture/test_capture.py"
            --binary "$<TARGET_FILE:mcr_reconstruct>"
            --evidence "${CMAKE_CURRENT_BINARY_DIR}/capture-validation.json")
        set_tests_properties(minecraft_capture_compatibility PROPERTIES LABELS "capture" TIMEOUT 180)
        add_test(NAME minecraft_capture_interpretation COMMAND "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/capture/test_interpretation.py"
            --binary "$<TARGET_FILE:mcr_reconstruct_observations>"
            --evidence "${CMAKE_CURRENT_BINARY_DIR}/interpretation-validation.json")
        set_tests_properties(minecraft_capture_interpretation PROPERTIES LABELS "capture" TIMEOUT 240)
    endif()
    function(mcr_test name source)
        add_executable(${name} ${source})
        target_include_directories(${name} PRIVATE tests)
        target_link_libraries(${name} PRIVATE mcr_experiments)
        add_test(NAME ${name} COMMAND ${name})
    endfunction()
    add_test(NAME a1_benchmark_smoke COMMAND mcr_a1_benchmark
        --output "${CMAKE_CURRENT_BINARY_DIR}/a1_benchmark_smoke" --repetitions 1 --limit-per-suite 2 --csv-rows-per-file 1)
    mcr_test(geometry_tests tests/geometry_tests.cpp)
    mcr_test(render_tests tests/render_tests.cpp)
    mcr_test(a1_render_tests tests/a1_render_tests.cpp)
    mcr_test(a1_geometry_tests tests/a1_geometry_tests.cpp)
    mcr_test(a2_geometry_tests tests/a2_geometry_tests.cpp)
    mcr_test(a2_inference_tests tests/a2_inference_tests.cpp)
    mcr_test(constraint_tests tests/constraint_tests.cpp)
    mcr_test(a1_constraint_tests tests/a1_constraint_tests.cpp)
    mcr_test(a1_propagation_tests tests/a1_propagation_tests.cpp)
    target_compile_definitions(a1_propagation_tests PRIVATE
        MCR_A1_PROPAGATION_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/a1_propagation.txt")
    mcr_test(a1_feasibility_tests tests/a1_feasibility_tests.cpp)
    target_compile_definitions(a1_feasibility_tests PRIVATE
        MCR_A1_PROPAGATION_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/a1_propagation.txt")
    mcr_test(a1_support_query_tests tests/a1_support_query_tests.cpp)
    target_compile_definitions(a1_support_query_tests PRIVATE
        MCR_A1_PROPAGATION_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/a1_propagation.txt")
    mcr_test(a1_projection_tests tests/a1_projection_tests.cpp)
    target_compile_definitions(a1_projection_tests PRIVATE
        MCR_A1_PROPAGATION_FIXTURE="${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/a1_propagation.txt")
    mcr_test(inference_tests tests/inference_tests.cpp)
    mcr_test(adversarial_tests tests/adversarial_tests.cpp)
    option(MCR_ENABLE_PYTHON_ORACLE "Validate C++ against the frozen Python/NumPy oracle" ON)
    if(MCR_ENABLE_PYTHON_ORACLE)
        find_package(Python3 3.10 COMPONENTS Interpreter REQUIRED)
        execute_process(COMMAND "${Python3_EXECUTABLE}" -c "import numpy"
                        RESULT_VARIABLE MCR_NUMPY_STATUS ERROR_QUIET)
        if(NOT MCR_NUMPY_STATUS EQUAL 0)
            message(FATAL_ERROR "Cross-language tests require NumPy; install it or set MCR_ENABLE_PYTHON_ORACLE=OFF")
        endif()
        set(MCR_ORACLE_DIR "${CMAKE_CURRENT_BINARY_DIR}/oracle")
        add_test(NAME python_oracle_export COMMAND "${Python3_EXECUTABLE}"
                 "${CMAKE_CURRENT_SOURCE_DIR}/tests/oracle/export_a0.py" "${MCR_ORACLE_DIR}")
        set_tests_properties(python_oracle_export PROPERTIES FIXTURES_SETUP python_a0)
        add_test(NAME python_render_agreement COMMAND render_tests "${MCR_ORACLE_DIR}")
        set_tests_properties(python_render_agreement PROPERTIES FIXTURES_REQUIRED python_a0)
        add_executable(a0_acceptance tests/a0_acceptance.cpp)
        target_include_directories(a0_acceptance PRIVATE tests)
        target_link_libraries(a0_acceptance PRIVATE mcr_experiments)
        add_test(NAME a0_acceptance COMMAND a0_acceptance "${MCR_ORACLE_DIR}"
                 "${CMAKE_CURRENT_BINARY_DIR}/a0_acceptance.json")
        set_tests_properties(a0_acceptance PROPERTIES FIXTURES_REQUIRED python_a0)
        set(MCR_A1_ORACLE_DIR "${CMAKE_CURRENT_BINARY_DIR}/oracle_a1" CACHE PATH "A1 oracle fixture directory")
        add_test(NAME python_a1_oracle_export COMMAND "${Python3_EXECUTABLE}"
                 "${CMAKE_CURRENT_SOURCE_DIR}/tests/oracle/export_a1.py" "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_oracle_export PROPERTIES FIXTURES_SETUP python_a1)
        add_test(NAME python_a1_render_agreement COMMAND a1_render_tests "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_render_agreement PROPERTIES FIXTURES_REQUIRED python_a1)
        add_test(NAME python_a1_constraint_agreement COMMAND a1_constraint_tests "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_constraint_agreement PROPERTIES FIXTURES_REQUIRED python_a1)
        add_test(NAME python_a1_propagation_export COMMAND "${Python3_EXECUTABLE}"
                 "${CMAKE_CURRENT_SOURCE_DIR}/tests/oracle/export_a1_propagation.py" "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_propagation_export PROPERTIES FIXTURES_SETUP python_a1_propagation)
        add_test(NAME python_a1_propagation_agreement COMMAND a1_propagation_tests "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_propagation_agreement PROPERTIES FIXTURES_REQUIRED python_a1_propagation)
        add_test(NAME python_a1_feasibility_export COMMAND "${Python3_EXECUTABLE}"
                 "${CMAKE_CURRENT_SOURCE_DIR}/tests/oracle/export_a1_feasibility.py" "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_feasibility_export PROPERTIES FIXTURES_SETUP python_a1_feasibility)
        add_test(NAME python_a1_feasibility_agreement COMMAND a1_feasibility_tests "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_feasibility_agreement PROPERTIES FIXTURES_REQUIRED python_a1_feasibility)
        add_test(NAME python_a1_support_query_export COMMAND "${Python3_EXECUTABLE}"
                 "${CMAKE_CURRENT_SOURCE_DIR}/tests/oracle/export_a1_support_query.py" "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_support_query_export PROPERTIES FIXTURES_SETUP python_a1_support_query)
        add_test(NAME python_a1_support_query_agreement COMMAND a1_support_query_tests "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_support_query_agreement PROPERTIES FIXTURES_REQUIRED python_a1_support_query)
        add_test(NAME python_a1_projection_export COMMAND "${Python3_EXECUTABLE}"
                 "${CMAKE_CURRENT_SOURCE_DIR}/tests/oracle/export_a1_projection.py" "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_projection_export PROPERTIES
            FIXTURES_REQUIRED python_a1_support_query FIXTURES_SETUP python_a1_projection)
        add_test(NAME python_a1_projection_agreement COMMAND a1_projection_tests "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_projection_agreement PROPERTIES FIXTURES_REQUIRED python_a1_projection)
        add_test(NAME python_a1_acceptance_export COMMAND "${Python3_EXECUTABLE}"
                 "${CMAKE_CURRENT_SOURCE_DIR}/tests/oracle/export_a1_acceptance.py" "${MCR_A1_ORACLE_DIR}")
        set_tests_properties(python_a1_acceptance_export PROPERTIES FIXTURES_SETUP python_a1_acceptance)
        add_executable(a1_acceptance tests/a1_acceptance.cpp)
        target_include_directories(a1_acceptance PRIVATE tests)
        target_link_libraries(a1_acceptance PRIVATE mcr_experiments)
        add_test(NAME a1_acceptance COMMAND a1_acceptance "${MCR_A1_ORACLE_DIR}"
                 "${CMAKE_CURRENT_BINARY_DIR}/a1_acceptance.json")
        set_tests_properties(a1_acceptance PROPERTIES FIXTURES_REQUIRED python_a1_acceptance)
        set(MCR_A2_ORACLE_DIR "${CMAKE_CURRENT_BINARY_DIR}/oracle_a2" CACHE PATH "A2 oracle fixture directory")
        add_test(NAME python_a2_acceptance_export COMMAND "${Python3_EXECUTABLE}"
                 "${CMAKE_CURRENT_SOURCE_DIR}/tests/oracle/export_a2_acceptance.py" "${MCR_A2_ORACLE_DIR}")
        set_tests_properties(python_a2_acceptance_export PROPERTIES FIXTURES_SETUP python_a2_acceptance)
        add_executable(a2_acceptance tests/a2_acceptance.cpp)
        target_include_directories(a2_acceptance PRIVATE tests)
        target_link_libraries(a2_acceptance PRIVATE mcr_experiments)
        add_test(NAME a2_acceptance COMMAND a2_acceptance "${MCR_A2_ORACLE_DIR}"
                 "${CMAKE_CURRENT_BINARY_DIR}/a2_acceptance.json")
        set_tests_properties(a2_acceptance PROPERTIES FIXTURES_REQUIRED python_a2_acceptance)
    endif()
endif()
