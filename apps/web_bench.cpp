// Measurement backend for the web demo (web/server.py).
// Times the project's own sequential and OpenMP AES-CTR functions on one input
// and prints one JSON object per line, so the page can follow the run live.
#include "aes/aes128.hpp"
#include "crypto/aes_ctr.hpp"
#include "crypto/aes_ctr_openmp.hpp"

#include <algorithm>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <fstream>
#include <iostream>
#include <iterator>
#include <numeric>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include <omp.h>

namespace {

using Bytes = std::vector<std::uint8_t>;

// Same NIST example key/counter as the other project executables.
constexpr parallel_aes::aes::AES128::Key kKey{
    0x2b, 0x7e, 0x15, 0x16, 0x28, 0xae, 0xd2, 0xa6,
    0xab, 0xf7, 0x15, 0x88, 0x09, 0xcf, 0x4f, 0x3c,
};
constexpr parallel_aes::crypto::CounterBlock kCounter{
    0xf0, 0xf1, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7,
    0xf8, 0xf9, 0xfa, 0xfb, 0xfc, 0xfd, 0xfe, 0xff,
};

struct Options {
    std::string input;
    std::size_t size = 0;
    std::vector<int> threads;
    int runs = 5;
    int warmup = 1;
    std::string cipher_output;
    std::string recovered_output;
};

Options parse_options(int argc, char* argv[]) {
    Options options;
    for (int index = 1; index + 1 < argc; index += 2) {
        const std::string name = argv[index];
        const std::string value = argv[index + 1];
        if (name == "--input") {
            options.input = value;
        } else if (name == "--size") {
            options.size = std::stoull(value);
        } else if (name == "--threads") {
            std::istringstream list(value);
            for (std::string item; std::getline(list, item, ',');) {
                options.threads.push_back(std::stoi(item));
            }
        } else if (name == "--runs") {
            options.runs = std::stoi(value);
        } else if (name == "--warmup") {
            options.warmup = std::stoi(value);
        } else if (name == "--cipher-output") {
            options.cipher_output = value;
        } else if (name == "--recovered-output") {
            options.recovered_output = value;
        } else {
            throw std::invalid_argument("unknown option: " + name);
        }
    }
    if (argc % 2 == 0 || options.input.empty() == (options.size == 0) ||
        options.threads.empty() || options.runs < 1 || options.warmup < 0) {
        throw std::invalid_argument(
            "usage: aes_web_bench (--input FILE | --size BYTES) --threads 1,2,4 "
            "[--runs N] [--warmup N] [--cipher-output FILE] [--recovered-output FILE]");
    }
    return options;
}

Bytes read_file(const std::string& path) {
    std::ifstream file(path, std::ios::binary);
    if (!file) {
        throw std::runtime_error("cannot read " + path);
    }
    return Bytes(std::istreambuf_iterator<char>(file), {});
}

void write_file(const std::string& path, const Bytes& data) {
    if (path.empty()) {
        return;
    }
    std::ofstream file(path, std::ios::binary | std::ios::trunc);
    file.write(reinterpret_cast<const char*>(data.data()),
               static_cast<std::streamsize>(data.size()));
    if (!file) {
        throw std::runtime_error("cannot write " + path);
    }
}

// Same deterministic generator as apps/benchmark.cpp.
Bytes make_input(std::size_t byte_count) {
    Bytes input(byte_count);
    std::uint32_t state = 0x6d2b79f5U;
    for (std::size_t index = 0; index < input.size(); ++index) {
        state = state * 1664525U + 1013904223U;
        input[index] = static_cast<std::uint8_t>(
            (state >> 24U) ^ static_cast<std::uint32_t>(index & 0xffU));
    }
    return input;
}

}  // namespace

int main(int argc, char* argv[]) {
    try {
        const Options options = parse_options(argc, argv);
        const Bytes input =
            options.input.empty() ? make_input(options.size) : read_file(options.input);
        if (input.empty()) {
            throw std::runtime_error("input is empty");
        }

        const parallel_aes::aes::AES128 aes(kKey);
        Bytes reference;
        parallel_aes::crypto::aes_ctr_encrypt_sequential(input, reference, aes, kCounter);
        // Touched up front so page faults never land inside a timed run.
        Bytes output(input.size());

        std::cout << "{\"event\":\"start\",\"bytes\":" << input.size()
                  << ",\"blocks\":" << (input.size() + 15U) / 16U
                  << ",\"logical_cpus\":" << omp_get_num_procs() << '}' << std::endl;

        // requested == 0 is the dedicated sequential baseline (no OpenMP region).
        const auto measure = [&](int requested) {
            std::vector<double> times;
            int actual = 0;
            for (int run = -options.warmup; run < options.runs; ++run) {
                const auto start = std::chrono::steady_clock::now();
                if (requested == 0) {
                    parallel_aes::crypto::aes_ctr_encrypt_sequential(
                        input, output, aes, kCounter);
                } else {
                    actual = parallel_aes::crypto::aes_ctr_encrypt_openmp(
                        input, output, aes, kCounter, requested);
                }
                const auto finish = std::chrono::steady_clock::now();
                if (run < 0) {
                    continue;
                }
                times.push_back(
                    std::chrono::duration<double, std::milli>(finish - start).count());
                std::cout << "{\"event\":\"run\",\"threads\":" << requested
                          << ",\"run\":" << run + 1 << ",\"ms\":" << times.back() << '}'
                          << std::endl;
            }
            const bool identical = output == reference;
            std::sort(times.begin(), times.end());
            const std::size_t middle = times.size() / 2;
            const double median = times.size() % 2 != 0
                ? times[middle]
                : (times[middle - 1] + times[middle]) / 2.0;
            const double mean = std::accumulate(times.begin(), times.end(), 0.0) /
                                static_cast<double>(times.size());
            std::cout << "{\"event\":\"result\",\"threads\":" << requested
                      << ",\"actual\":" << actual << ",\"median\":" << median
                      << ",\"mean\":" << mean << ",\"min\":" << times.front()
                      << ",\"max\":" << times.back()
                      << ",\"identical\":" << (identical ? "true" : "false") << '}'
                      << std::endl;
        };

        measure(0);
        for (const int threads : options.threads) {
            measure(threads);
        }

        // CTR decryption is the same transform applied to the ciphertext.
        write_file(options.cipher_output, output);
        Bytes recovered;
        parallel_aes::crypto::aes_ctr_encrypt_openmp(
            output, recovered, aes, kCounter, options.threads.back());
        write_file(options.recovered_output, recovered);
        std::cout << "{\"event\":\"done\",\"recovered\":"
                  << (recovered == input ? "true" : "false") << '}' << std::endl;
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
