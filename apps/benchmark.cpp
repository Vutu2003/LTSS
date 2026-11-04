#include "aes/aes128.hpp"
#include "crypto/aes_ctr.hpp"
#include "crypto/aes_ctr_openmp.hpp"

#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <ctime>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include <omp.h>

#ifndef AES_BENCHMARK_BUILD_TYPE
#define AES_BENCHMARK_BUILD_TYPE "unknown"
#endif

#ifndef AES_BENCHMARK_CMAKE_VERSION
#define AES_BENCHMARK_CMAKE_VERSION "unknown"
#endif

#ifndef AES_BENCHMARK_COMPILER_ID
#define AES_BENCHMARK_COMPILER_ID "unknown"
#endif

#ifndef AES_BENCHMARK_COMPILE_FLAGS
#define AES_BENCHMARK_COMPILE_FLAGS "unknown"
#endif

namespace {

constexpr std::size_t kBytesPerMiB = 1024U * 1024U;
constexpr std::array<std::size_t, 5> kDataSizesMiB{1, 4, 16, 64, 256};
constexpr std::array<int, 5> kThreadCounts{1, 2, 4, 8, 16};

constexpr parallel_aes::aes::AES128::Key kBenchmarkKey{
    0x2b, 0x7e, 0x15, 0x16, 0x28, 0xae, 0xd2, 0xa6,
    0xab, 0xf7, 0x15, 0x88, 0x09, 0xcf, 0x4f, 0x3c,
};

constexpr parallel_aes::crypto::CounterBlock kBenchmarkCounter{
    0xf0, 0xf1, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7,
    0xf8, 0xf9, 0xfa, 0xfb, 0xfc, 0xfd, 0xfe, 0xff,
};

struct Options {
    int warmup_runs = 2;
    int measured_runs = 10;
    std::filesystem::path raw_output = "benchmarks/raw/aes_benchmark_raw.csv";
    std::filesystem::path metadata_output = "benchmarks/raw/benchmark_metadata.json";
};

struct Measurement {
    int actual_threads;
    double time_ms;
    double throughput_mib_s;
};

int parse_positive_int(std::string_view text, const char* option_name) {
    if (text.empty()) {
        throw std::invalid_argument(std::string(option_name) + " requires a value");
    }

    std::size_t parsed_characters = 0;
    const long value = std::stol(std::string(text), &parsed_characters, 10);
    if (parsed_characters != text.size() || value <= 0 ||
        value > std::numeric_limits<int>::max()) {
        throw std::invalid_argument(std::string(option_name) +
                                    " must be a positive integer");
    }
    return static_cast<int>(value);
}

Options parse_options(int argc, char* argv[]) {
    Options options;
    for (int index = 1; index < argc; ++index) {
        const std::string_view argument = argv[index];
        if (argument == "--help") {
            std::cout
                << "Usage: " << argv[0] << " [options]\n"
                << "  --warmup N       warm-up runs per configuration (default: 2)\n"
                << "  --runs N         measured runs per configuration (default: 10)\n"
                << "  --output PATH    raw CSV path\n"
                << "  --metadata PATH  environment metadata JSON path\n";
            std::exit(0);
        }

        if (index + 1 >= argc) {
            throw std::invalid_argument(std::string(argument) + " requires a value");
        }
        const std::string_view value = argv[++index];

        if (argument == "--warmup") {
            options.warmup_runs = parse_positive_int(value, "--warmup");
        } else if (argument == "--runs") {
            options.measured_runs = parse_positive_int(value, "--runs");
        } else if (argument == "--output") {
            options.raw_output = value;
        } else if (argument == "--metadata") {
            options.metadata_output = value;
        } else {
            throw std::invalid_argument("Unknown option: " + std::string(argument));
        }
    }
    return options;
}

std::vector<std::uint8_t> make_deterministic_input(std::size_t byte_count) {
    std::vector<std::uint8_t> input(byte_count);
    std::uint32_t state = 0x6d2b79f5U;
    for (std::size_t index = 0; index < input.size(); ++index) {
        state = state * 1664525U + 1013904223U;
        input[index] = static_cast<std::uint8_t>(
            (state >> 24U) ^ static_cast<std::uint32_t>(index & 0xffU));
    }
    return input;
}

std::uint64_t consume_output(const std::vector<std::uint8_t>& output) noexcept {
    std::uint64_t checksum = static_cast<std::uint64_t>(output.size());
    if (output.empty()) {
        return checksum;
    }

    constexpr std::array<std::size_t, 5> numerators{0, 1, 2, 3, 4};
    for (const std::size_t numerator : numerators) {
        const std::size_t position =
            numerator == 4 ? output.size() - 1 : (output.size() * numerator) / 4;
        checksum = (checksum * 1099511628211ULL) ^ output[position];
    }
    return checksum;
}

template <typename Transform>
Measurement measure_transform(double data_size_mib, Transform&& transform) {
    const auto start = std::chrono::steady_clock::now();
    const int actual_threads = transform();
    const auto finish = std::chrono::steady_clock::now();
    const double elapsed_seconds =
        std::chrono::duration<double>(finish - start).count();
    if (!(elapsed_seconds > 0.0) || !std::isfinite(elapsed_seconds)) {
        throw std::runtime_error("Invalid non-positive benchmark duration");
    }

    return Measurement{
        actual_threads,
        elapsed_seconds * 1000.0,
        data_size_mib / elapsed_seconds,
    };
}

std::string cpu_model() {
    std::ifstream cpu_info("/proc/cpuinfo");
    std::string line;
    while (std::getline(cpu_info, line)) {
        constexpr std::string_view prefix = "model name";
        if (line.compare(0, prefix.size(), prefix) == 0) {
            const auto separator = line.find(':');
            if (separator != std::string::npos) {
                const auto first = line.find_first_not_of(" \t", separator + 1);
                return first == std::string::npos ? "unknown" : line.substr(first);
            }
        }
    }
    return "unknown";
}

std::string environment_value(const char* name) {
    const char* value = std::getenv(name);
    return value == nullptr ? "<unset>" : value;
}

std::string json_escape(std::string_view value) {
    std::string escaped;
    escaped.reserve(value.size());
    for (const char character : value) {
        switch (character) {
            case '\\':
                escaped += "\\\\";
                break;
            case '"':
                escaped += "\\\"";
                break;
            case '\n':
                escaped += "\\n";
                break;
            case '\r':
                escaped += "\\r";
                break;
            case '\t':
                escaped += "\\t";
                break;
            default:
                escaped += character;
                break;
        }
    }
    return escaped;
}

std::string utc_timestamp() {
    const std::time_t now = std::time(nullptr);
    std::tm utc{};
    gmtime_r(&now, &utc);
    std::array<char, 32> buffer{};
    if (std::strftime(buffer.data(), buffer.size(), "%Y-%m-%dT%H:%M:%SZ", &utc) == 0) {
        return "unknown";
    }
    return buffer.data();
}

const char* openmp_version() noexcept {
#if _OPENMP >= 202411
    return "6.0";
#elif _OPENMP >= 202111
    return "5.2";
#elif _OPENMP >= 202011
    return "5.1";
#elif _OPENMP >= 201811
    return "5.0";
#elif _OPENMP >= 201511
    return "4.5";
#else
    return "pre-4.5";
#endif
}

void write_metadata(
    const Options& options,
    std::size_t measured_rows,
    std::uint64_t checksum_sink) {
    const auto parent = options.metadata_output.parent_path();
    if (!parent.empty()) {
        std::filesystem::create_directories(parent);
    }
    std::ofstream output(options.metadata_output, std::ios::trunc);
    if (!output) {
        throw std::runtime_error(
            "Cannot open benchmark metadata: " + options.metadata_output.string());
    }

    const std::string flags = AES_BENCHMARK_COMPILE_FLAGS;
    const bool march_native = flags.find("-march=native") != std::string::npos;
    const bool maes_flag = flags.find("-maes") != std::string::npos;

    output << "{\n"
           << "  \"completed\": true,\n"
           << "  \"generated_at_utc\": \"" << utc_timestamp() << "\",\n"
           << "  \"cpu_model\": \"" << json_escape(cpu_model()) << "\",\n"
           << "  \"logical_processors\": " << omp_get_num_procs() << ",\n"
           << "  \"compiler\": \"" << AES_BENCHMARK_COMPILER_ID << ' '
           << json_escape(__VERSION__) << "\",\n"
           << "  \"cmake_version\": \"" << AES_BENCHMARK_CMAKE_VERSION << "\",\n"
           << "  \"openmp_version\": \"" << openmp_version() << "\",\n"
           << "  \"openmp_macro\": " << _OPENMP << ",\n"
           << "  \"openmp_max_threads\": " << omp_get_max_threads() << ",\n"
           << "  \"openmp_dynamic\": " << (omp_get_dynamic() != 0 ? "true" : "false")
           << ",\n"
           << "  \"openmp_thread_limit\": " << omp_get_thread_limit() << ",\n"
           << "  \"OMP_NUM_THREADS\": \""
           << json_escape(environment_value("OMP_NUM_THREADS")) << "\",\n"
           << "  \"OMP_PROC_BIND\": \""
           << json_escape(environment_value("OMP_PROC_BIND")) << "\",\n"
           << "  \"OMP_PLACES\": \""
           << json_escape(environment_value("OMP_PLACES")) << "\",\n"
           << "  \"build_type\": \"" << AES_BENCHMARK_BUILD_TYPE << "\",\n"
           << "  \"compiler_flags\": \"" << json_escape(flags) << "\",\n"
           << "  \"march_native_enabled\": " << (march_native ? "true" : "false")
           << ",\n"
           << "  \"maes_enabled\": " << (maes_flag ? "true" : "false") << ",\n"
           << "  \"aes_ni_intrinsics\": false,\n"
           << "  \"warmup_runs\": " << options.warmup_runs << ",\n"
           << "  \"measured_runs\": " << options.measured_runs << ",\n"
           << "  \"measured_rows\": " << measured_rows << ",\n"
           << "  \"data_sizes_mib\": [1, 4, 16, 64, 256],\n"
           << "  \"thread_counts\": [1, 2, 4, 8, 16],\n"
           << "  \"schedule\": \"static\",\n"
           << "  \"run_order\": \"for each size: sequential, OpenMP 1, 2, 4, 8, 16\",\n"
           << "  \"input_generation\": \"deterministic 32-bit LCG plus byte index\",\n"
           << "  \"timing_scope\": \"AES-CTR transform call only\",\n"
           << "  \"key_expansion_timed\": false,\n"
           << "  \"input_generation_timed\": false,\n"
           << "  \"file_io_timed\": false,\n"
           << "  \"output_preallocated\": true,\n"
           << "  \"openmp_parallel_region_overhead_timed\": true,\n"
           << "  \"checksum_sink\": " << checksum_sink << "\n"
           << "}\n";
    if (!output) {
        throw std::runtime_error(
            "Cannot write benchmark metadata: " + options.metadata_output.string());
    }
}

void write_csv_row(
    std::ofstream& csv,
    std::string_view implementation,
    std::size_t data_size_bytes,
    std::size_t data_size_mib,
    int requested_threads,
    int run,
    const Measurement& measurement) {
    const std::size_t aes_blocks = data_size_bytes / parallel_aes::aes::AES128::block_size +
        (data_size_bytes % parallel_aes::aes::AES128::block_size != 0 ? 1U : 0U);
    csv << implementation << ',' << data_size_bytes << ',' << data_size_mib << ','
        << aes_blocks << ',' << requested_threads << ',' << measurement.actual_threads << ','
        << run << ',' << std::fixed << std::setprecision(9) << measurement.time_ms << ','
        << measurement.throughput_mib_s << '\n';
    csv.flush();
    if (!csv) {
        throw std::runtime_error("Failed while writing raw benchmark CSV");
    }
}

}  // namespace

int main(int argc, char* argv[]) {
    try {
        const Options options = parse_options(argc, argv);
        const auto raw_parent = options.raw_output.parent_path();
        if (!raw_parent.empty()) {
            std::filesystem::create_directories(raw_parent);
        }

        std::ofstream csv(options.raw_output, std::ios::trunc);
        if (!csv) {
            throw std::runtime_error(
                "Cannot open raw benchmark CSV: " + options.raw_output.string());
        }
        csv << "implementation,data_size_bytes,data_size_mib,aes_blocks,"
               "threads_requested,threads_actual,run,time_ms,throughput_mib_s\n";

        const parallel_aes::aes::AES128 aes(kBenchmarkKey);
        std::uint64_t checksum_sink = 0;
        std::size_t measured_rows = 0;

        std::cout << "AES-128-CTR benchmark\n"
                  << "Warm-up runs per configuration: " << options.warmup_runs << '\n'
                  << "Measured runs per configuration: " << options.measured_runs << '\n'
                  << "Raw output: " << options.raw_output.string() << '\n';

        for (const std::size_t data_size_mib : kDataSizesMiB) {
            const std::size_t data_size_bytes = data_size_mib * kBytesPerMiB;
            std::cout << "Preparing " << data_size_mib << " MiB input...\n";
            const std::vector<std::uint8_t> input =
                make_deterministic_input(data_size_bytes);
            std::vector<std::uint8_t> reference(data_size_bytes);
            std::vector<std::uint8_t> output(data_size_bytes);

            parallel_aes::crypto::aes_ctr_encrypt_sequential(
                input, reference, aes, kBenchmarkCounter);
            checksum_sink ^= consume_output(reference);

            for (const int requested_threads : kThreadCounts) {
                const int actual_threads = parallel_aes::crypto::aes_ctr_encrypt_openmp(
                    input, output, aes, kBenchmarkCounter, requested_threads);
                if (output != reference) {
                    throw std::runtime_error(
                        "Correctness prerequisite failed at " +
                        std::to_string(data_size_mib) + " MiB with requested threads " +
                        std::to_string(requested_threads));
                }
                if (actual_threads <= 0 || actual_threads > requested_threads) {
                    throw std::runtime_error("OpenMP reported an invalid actual team size");
                }
                checksum_sink ^= consume_output(output);
            }
            std::cout << "Correctness prerequisite: PASS for "
                      << data_size_mib << " MiB\n";

            for (int warmup = 0; warmup < options.warmup_runs; ++warmup) {
                parallel_aes::crypto::aes_ctr_encrypt_sequential(
                    input, output, aes, kBenchmarkCounter);
                checksum_sink ^= consume_output(output);
            }
            for (int run = 1; run <= options.measured_runs; ++run) {
                const Measurement measurement = measure_transform(
                    static_cast<double>(data_size_mib), [&]() {
                        parallel_aes::crypto::aes_ctr_encrypt_sequential(
                            input, output, aes, kBenchmarkCounter);
                        return 0;
                    });
                checksum_sink ^= consume_output(output);
                write_csv_row(csv, "sequential", data_size_bytes, data_size_mib,
                              0, run, measurement);
                ++measured_rows;
            }
            std::cout << "Measured sequential " << data_size_mib << " MiB\n";

            for (const int requested_threads : kThreadCounts) {
                int expected_actual_threads = 0;
                for (int warmup = 0; warmup < options.warmup_runs; ++warmup) {
                    expected_actual_threads = parallel_aes::crypto::aes_ctr_encrypt_openmp(
                        input, output, aes, kBenchmarkCounter, requested_threads);
                    checksum_sink ^= consume_output(output);
                }

                for (int run = 1; run <= options.measured_runs; ++run) {
                    const Measurement measurement = measure_transform(
                        static_cast<double>(data_size_mib), [&]() {
                            return parallel_aes::crypto::aes_ctr_encrypt_openmp(
                                input, output, aes, kBenchmarkCounter, requested_threads);
                        });
                    if (measurement.actual_threads != expected_actual_threads) {
                        throw std::runtime_error(
                            "Actual OpenMP team size changed within one configuration");
                    }
                    checksum_sink ^= consume_output(output);
                    write_csv_row(csv, "openmp", data_size_bytes, data_size_mib,
                                  requested_threads, run, measurement);
                    ++measured_rows;
                }
                std::cout << "Measured OpenMP " << data_size_mib << " MiB, requested="
                          << requested_threads << ", actual="
                          << expected_actual_threads << '\n';
            }
        }

        csv.close();
        write_metadata(options, measured_rows, checksum_sink);
        std::cout << "Benchmark complete: " << measured_rows << " measured rows\n"
                  << "Metadata: " << options.metadata_output.string() << '\n'
                  << "Checksum sink: " << checksum_sink << '\n';
    } catch (const std::exception& error) {
        std::cerr << "Benchmark failed: " << error.what() << '\n';
        return 1;
    }

    return 0;
}
