cmake_minimum_required(VERSION 3.16)
project(drone_swarm_scheduler LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Honor existing build trees that supplied the legacy option.
if(DEFINED USE_MPI)
    if(DEFINED MPT_ENABLE_MPI)
        if((USE_MPI AND NOT MPT_ENABLE_MPI) OR (MPT_ENABLE_MPI AND NOT USE_MPI))
            message(FATAL_ERROR "USE_MPI and MPT_ENABLE_MPI disagree. Remove USE_MPI or set both to the same value.")
        endif()
    else()
        set(MPT_ENABLE_MPI "${USE_MPI}")
    endif()
    message(DEPRECATION "USE_MPI is deprecated. Use MPT_ENABLE_MPI instead.")
else()
    option(MPT_ENABLE_MPI "Build the MPI distributed executor" OFF)
endif()
option(USE_GBENCH "Build optional Google Benchmark harness" OFF)
option(USE_TSAN "Enable ThreadSanitizer for race-freedom check (B4)" OFF)
option(USE_ASAN "Enable AddressSanitizer" OFF)

if(USE_ASAN AND USE_TSAN)
    message(FATAL_ERROR "USE_ASAN and USE_TSAN cannot both be ON. Configure separate build directories.")
endif()

if(USE_ASAN OR USE_TSAN)
    if(NOT CMAKE_SYSTEM_NAME STREQUAL "Linux" OR NOT CMAKE_CXX_COMPILER_ID MATCHES "^(GNU|Clang)$")
        message(FATAL_ERROR "Sanitizer builds require GNU or Clang on Linux. Disable USE_ASAN and USE_TSAN for this toolchain.")
    endif()
    if(USE_ASAN)
        set(mpt_sanitizer address)
    else()
        set(mpt_sanitizer thread)
    endif()
endif()

find_package(OpenMP REQUIRED)
if(NOT CMAKE_CONFIGURATION_TYPES AND NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

function(mpt_configure_target target)
    if(MSVC)
        target_compile_options(${target} PRIVATE /W4)
    else()
        target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic)
    endif()

    if(mpt_sanitizer)
        target_compile_options(${target} PRIVATE -fsanitize=${mpt_sanitizer} -fno-omit-frame-pointer -g -O1)
        get_target_property(target_type ${target} TYPE)
        if(NOT target_type STREQUAL "STATIC_LIBRARY")
            target_link_options(${target} PRIVATE -fsanitize=${mpt_sanitizer})
        endif()
    endif()
endfunction()

# Core scheduler library (Program 1 — NO MPI, NO networking)
add_library(swarm_core STATIC
    src/loader.cpp
    src/validator.cpp
    src/scheduler.cpp
)
target_include_directories(swarm_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_link_libraries(swarm_core PUBLIC OpenMP::OpenMP_CXX)
mpt_configure_target(swarm_core)

# Program 1 CLI: OpenMP Scheduler
add_executable(scheduler src/scheduler_main.cpp)
target_link_libraries(scheduler PRIVATE swarm_core)
mpt_configure_target(scheduler)

# Standalone built-in benchmark (zero external dependencies)
add_executable(scheduler_bench benchmarks/bench_main.cpp)
target_link_libraries(scheduler_bench PRIVATE swarm_core)
mpt_configure_target(scheduler_bench)

# Unit tests + CTest
enable_testing()
add_executable(test_scheduler tests/test_scheduler.cpp)
target_link_libraries(test_scheduler PRIVATE swarm_core)
mpt_configure_target(test_scheduler)
add_test(NAME scheduler_unit_tests COMMAND test_scheduler)

# Program 2: MPI Graph-Shaped Executor
if(MPT_ENABLE_MPI)
    find_package(MPI REQUIRED COMPONENTS CXX)
    add_executable(executor src/executor_mpi_main.cpp)
    target_link_libraries(executor PRIVATE swarm_core MPI::MPI_CXX)
    mpt_configure_target(executor)
endif()

# Optional Google Benchmark harness (Pseudocode 5)
if(USE_GBENCH)
    find_package(benchmark REQUIRED)
    add_executable(bench_google benchmarks/bench_google.cpp)
    target_link_libraries(bench_google PRIVATE swarm_core benchmark::benchmark)
    mpt_configure_target(bench_google)
endif()
