#include "aes/aes128.hpp"
#include "crypto/aes_ctr.hpp"
#include "utils/binary_file.hpp"

#include <array>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <vector>

namespace {

// TEST / DEVELOPMENT ONLY. This fixed key and counter are intentionally
// deterministic for reproducible coursework; they are not secure key
// management and must not be used to protect real data.
constexpr parallel_aes::aes::AES128::Key kDevelopmentKey{
    0x2b, 0x7e, 0x15, 0x16, 0x28, 0xae, 0xd2, 0xa6,
    0xab, 0xf7, 0x15, 0x88, 0x09, 0xcf, 0x4f, 0x3c,
};

constexpr parallel_aes::crypto::CounterBlock kDevelopmentCounter{
    0xf0, 0xf1, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7,
    0xf8, 0xf9, 0xfa, 0xfb, 0xfc, 0xfd, 0xfe, 0xff,
};

}  // namespace

int main(int argc, char* argv[]) {
    if (argc != 3) {
        std::cerr << "Usage: " << argv[0] << " <input_file> <encrypted_output_file>\n";
        return 2;
    }

    try {
        const std::filesystem::path input_path = argv[1];
        const std::filesystem::path output_path = argv[2];
        const std::vector<std::uint8_t> input =
            parallel_aes::utils::read_binary_file(input_path);
        std::vector<std::uint8_t> encrypted(input.size());

        const parallel_aes::aes::AES128 aes(kDevelopmentKey);
        const auto start = std::chrono::steady_clock::now();
        parallel_aes::crypto::aes_ctr_encrypt_sequential(
            input, encrypted, aes, kDevelopmentCounter);
        const auto finish = std::chrono::steady_clock::now();

        parallel_aes::utils::write_binary_file(output_path, encrypted);

        constexpr double bytes_per_mib = 1024.0 * 1024.0;
        const double data_mib = static_cast<double>(input.size()) / bytes_per_mib;
        const double elapsed_seconds =
            std::chrono::duration<double>(finish - start).count();
        const double elapsed_ms = elapsed_seconds * 1000.0;
        const double throughput_mib_per_second =
            elapsed_seconds > 0.0 ? data_mib / elapsed_seconds : 0.0;
        const std::size_t block_count = input.size() / parallel_aes::aes::AES128::block_size +
            (input.size() % parallel_aes::aes::AES128::block_size != 0 ? 1U : 0U);

        std::cout << "Sequential AES-128-CTR encryption complete\n"
                  << "WARNING: fixed test key/counter; development use only\n"
                  << "Input size: " << input.size() << " bytes ("
                  << std::fixed << std::setprecision(6) << data_mib << " MiB)\n"
                  << "AES blocks: " << block_count << '\n'
                  << "Encryption time: " << elapsed_ms << " ms\n"
                  << "Throughput: " << std::setprecision(3)
                  << throughput_mib_per_second << " MiB/s\n"
                  << "Output path: " << output_path.string() << '\n';
    } catch (const std::exception& error) {
        std::cerr << "Encryption failed: " << error.what() << '\n';
        return 1;
    }

    return 0;
}
