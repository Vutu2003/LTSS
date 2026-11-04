#include "aes/aes128.hpp"
#include "crypto/aes_ctr.hpp"
#include "crypto/aes_ctr_openmp.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <functional>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

using parallel_aes::aes::AES128;
using parallel_aes::crypto::CounterBlock;

constexpr AES128::Key kTestKey{
    0x2b, 0x7e, 0x15, 0x16, 0x28, 0xae, 0xd2, 0xa6,
    0xab, 0xf7, 0x15, 0x88, 0x09, 0xcf, 0x4f, 0x3c,
};

constexpr CounterBlock kTestCounter{
    0xf0, 0xf1, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7,
    0xf8, 0xf9, 0xfa, 0xfb, 0xfc, 0xfd, 0xfe, 0xff,
};

constexpr std::array<std::size_t, 11> kInputSizes{
    0, 1, 15, 16, 17, 31, 32, 33, 256, 4096, 65536,
};

constexpr std::array<int, 5> kThreadCounts{1, 2, 4, 8, 16};

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

std::vector<std::uint8_t> make_input(std::size_t size) {
    std::vector<std::uint8_t> input(size);
    for (std::size_t index = 0; index < size; ++index) {
        input[index] = static_cast<std::uint8_t>((index * 41U + size * 7U + 11U) & 0xffU);
    }
    return input;
}

void verify_actual_team_size(int requested, int actual) {
    require(actual > 0, "OpenMP reported a non-positive team size");
    require(actual <= requested,
            "OpenMP actual team size exceeds the num_threads request");
}

void test_empty_input() {
    const AES128 aes(kTestKey);
    const std::vector<std::uint8_t> input;
    std::vector<std::uint8_t> output{0xaa};
    const int actual = parallel_aes::crypto::aes_ctr_encrypt_openmp(
        input, output, aes, kTestCounter, 4);

    require(output.empty(), "OpenMP output is not empty for empty input");
    verify_actual_team_size(4, actual);
}

void test_sequential_matches_openmp() {
    const AES128 aes(kTestKey);

    for (const std::size_t size : kInputSizes) {
        const auto input = make_input(size);
        std::vector<std::uint8_t> sequential;
        parallel_aes::crypto::aes_ctr_encrypt_sequential(
            input, sequential, aes, kTestCounter);

        for (const int requested : kThreadCounts) {
            std::vector<std::uint8_t> parallel;
            const int actual = parallel_aes::crypto::aes_ctr_encrypt_openmp(
                input, parallel, aes, kTestCounter, requested);

            verify_actual_team_size(requested, actual);
            require(parallel.size() == input.size(),
                    "OpenMP output size mismatch at input size " + std::to_string(size));
            require(parallel == sequential,
                    "Sequential/OpenMP mismatch at size " + std::to_string(size) +
                        " with requested threads " + std::to_string(requested));
        }
    }
}

void test_determinism_and_thread_counts() {
    const AES128 aes(kTestKey);
    const auto input = make_input(65536);
    std::vector<std::uint8_t> sequential;
    parallel_aes::crypto::aes_ctr_encrypt_sequential(
        input, sequential, aes, kTestCounter);

    for (const int requested : kThreadCounts) {
        std::vector<std::uint8_t> first;
        std::vector<std::uint8_t> second;
        const int first_actual = parallel_aes::crypto::aes_ctr_encrypt_openmp(
            input, first, aes, kTestCounter, requested);
        const int second_actual = parallel_aes::crypto::aes_ctr_encrypt_openmp(
            input, second, aes, kTestCounter, requested);

        verify_actual_team_size(requested, first_actual);
        verify_actual_team_size(requested, second_actual);
        require(first == second,
                "OpenMP output is not deterministic with requested threads " +
                    std::to_string(requested));
        require(first == sequential,
                "Thread-count output differs from sequential with requested threads " +
                    std::to_string(requested));

        std::cout << "[TEAM] requested=" << requested
                  << " actual=" << first_actual << '\n';
    }
}

void test_openmp_round_trip() {
    const AES128 aes(kTestKey);
    const auto plaintext = make_input(4099);

    for (const int requested : kThreadCounts) {
        std::vector<std::uint8_t> ciphertext;
        std::vector<std::uint8_t> recovered_openmp;
        parallel_aes::crypto::aes_ctr_encrypt_openmp(
            plaintext, ciphertext, aes, kTestCounter, requested);
        parallel_aes::crypto::aes_ctr_encrypt_openmp(
            ciphertext, recovered_openmp, aes, kTestCounter, requested);
        require(recovered_openmp == plaintext,
                "OpenMP/OpenMP round trip failed with requested threads " +
                    std::to_string(requested));

        std::vector<std::uint8_t> recovered_sequential;
        parallel_aes::crypto::aes_ctr_encrypt_sequential(
            ciphertext, recovered_sequential, aes, kTestCounter);
        require(recovered_sequential == plaintext,
                "OpenMP/sequential round trip failed with requested threads " +
                    std::to_string(requested));
    }
}

void test_invalid_thread_counts() {
    const AES128 aes(kTestKey);
    const auto input = make_input(16);
    std::vector<std::uint8_t> output;

    for (const int invalid : {0, -1}) {
        bool threw = false;
        try {
            parallel_aes::crypto::aes_ctr_encrypt_openmp(
                input, output, aes, kTestCounter, invalid);
        } catch (const std::invalid_argument&) {
            threw = true;
        }
        require(threw, "Invalid thread count was accepted: " + std::to_string(invalid));
    }
}

bool run_test(const char* name, const std::function<void()>& test) {
    try {
        test();
        std::cout << "[PASS] " << name << '\n';
        return true;
    } catch (const std::exception& error) {
        std::cerr << "[FAIL] " << name << ": " << error.what() << '\n';
        return false;
    }
}

}  // namespace

int main() {
    bool all_passed = true;
    all_passed &= run_test("OpenMP empty-input test", test_empty_input);
    all_passed &= run_test(
        "sequential versus OpenMP test", test_sequential_matches_openmp);
    all_passed &= run_test(
        "OpenMP determinism and thread-count test", test_determinism_and_thread_counts);
    all_passed &= run_test("OpenMP round-trip test", test_openmp_round_trip);
    all_passed &= run_test("OpenMP invalid-thread-count test", test_invalid_thread_counts);
    return all_passed ? 0 : 1;
}
