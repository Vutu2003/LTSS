cmake_minimum_required(VERSION 3.16)

project(
    ParallelImageAES
    VERSION 0.1.0
    DESCRIPTION "Parallel image encryption and decryption using AES with OpenMP"
    LANGUAGES CXX
)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(OpenMP REQUIRED)
find_library(ZLIB_LIBRARY NAMES z)
if(NOT ZLIB_LIBRARY)
    find_file(
        ZLIB_RUNTIME_LIBRARY
        NAMES libz.so.1
        PATHS /lib /usr/lib
        PATH_SUFFIXES x86_64-linux-gnu aarch64-linux-gnu
    )
    set(ZLIB_LIBRARY "${ZLIB_RUNTIME_LIBRARY}")
endif()
if(NOT ZLIB_LIBRARY)
    message(FATAL_ERROR "A zlib runtime library is required for PNG image I/O")
endif()

# Shared warning policy for project-owned code.
add_library(project_options INTERFACE)
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(project_options INTERFACE -Wall -Wextra -Wpedantic)
elseif(MSVC)
    target_compile_options(project_options INTERFACE /W4)
endif()

# OpenMP is deliberately separate so the sequential baseline does not compile
# or link with OpenMP. Future parallel targets can opt in explicitly.
add_library(openmp_support INTERFACE)
target_link_libraries(openmp_support INTERFACE OpenMP::OpenMP_CXX)

add_library(aes_core STATIC src/aes/aes128.cpp)
target_include_directories(aes_core PUBLIC "${PROJECT_SOURCE_DIR}/include")
target_link_libraries(aes_core PRIVATE project_options)

add_library(crypto_core STATIC src/crypto/aes_ctr.cpp)
target_include_directories(crypto_core PUBLIC "${PROJECT_SOURCE_DIR}/include")
target_link_libraries(crypto_core PUBLIC aes_core PRIVATE project_options)

add_library(crypto_core_omp STATIC src/crypto/aes_ctr_openmp.cpp)
target_include_directories(crypto_core_omp PUBLIC "${PROJECT_SOURCE_DIR}/include")
target_link_libraries(
    crypto_core_omp
    PUBLIC crypto_core openmp_support
    PRIVATE project_options
)

add_library(project_utils STATIC src/utils/binary_file.cpp)
target_include_directories(project_utils PUBLIC "${PROJECT_SOURCE_DIR}/include")
target_link_libraries(project_utils PRIVATE project_options)

add_library(image_core STATIC src/image/rgb_image.cpp)
target_include_directories(image_core PUBLIC "${PROJECT_SOURCE_DIR}/include")
target_link_libraries(image_core PRIVATE project_options "${ZLIB_LIBRARY}")

add_executable(aes_setup apps/main.cpp)
target_link_libraries(aes_setup PRIVATE project_options openmp_support)

add_executable(aes_encrypt_seq apps/encrypt_seq.cpp)
target_link_libraries(
    aes_encrypt_seq
    PRIVATE crypto_core project_utils project_options
)

add_executable(aes_encrypt_omp apps/encrypt_omp.cpp)
target_link_libraries(
    aes_encrypt_omp
    PRIVATE crypto_core_omp project_utils project_options
)

add_executable(aes_benchmark apps/benchmark.cpp)
target_link_libraries(
    aes_benchmark
    PRIVATE crypto_core_omp project_options
)

add_executable(aes_rgb_image_demo apps/rgb_image_demo.cpp)
target_link_libraries(
    aes_rgb_image_demo
    PRIVATE crypto_core_omp image_core project_options
)

add_executable(aes_web_bench apps/web_bench.cpp)
target_link_libraries(aes_web_bench PRIVATE crypto_core_omp project_options)

set(AES_BENCHMARK_COMPILE_FLAGS
    "${CMAKE_CXX_FLAGS} ${CMAKE_CXX_FLAGS_RELEASE} -std=c++17"
)
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    string(APPEND AES_BENCHMARK_COMPILE_FLAGS " -Wall -Wextra -Wpedantic")
endif()
string(APPEND AES_BENCHMARK_COMPILE_FLAGS " ${OpenMP_CXX_FLAGS}")
string(STRIP "${AES_BENCHMARK_COMPILE_FLAGS}" AES_BENCHMARK_COMPILE_FLAGS)
target_compile_definitions(
    aes_benchmark
    PRIVATE
        AES_BENCHMARK_BUILD_TYPE="$<CONFIG>"
        AES_BENCHMARK_CMAKE_VERSION="${CMAKE_VERSION}"
        AES_BENCHMARK_COMPILER_ID="${CMAKE_CXX_COMPILER_ID}"
        AES_BENCHMARK_COMPILE_FLAGS="${AES_BENCHMARK_COMPILE_FLAGS}"
)

include(CTest)
if(BUILD_TESTING)
    add_executable(aes_tests tests/aes_tests.cpp)
    target_link_libraries(aes_tests PRIVATE crypto_core project_options)
    add_test(NAME aes_correctness COMMAND aes_tests)

    add_executable(aes_openmp_tests tests/aes_openmp_tests.cpp)
    target_link_libraries(
        aes_openmp_tests
        PRIVATE crypto_core_omp project_options
    )
    add_test(NAME aes_openmp_correctness COMMAND aes_openmp_tests)

    add_executable(rgb_image_tests tests/rgb_image_tests.cpp)
    target_link_libraries(
        rgb_image_tests
        PRIVATE crypto_core_omp image_core project_options
    )
    add_test(NAME rgb_image_correctness COMMAND rgb_image_tests)
endif()
