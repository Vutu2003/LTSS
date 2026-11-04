#include "aes/aes128.hpp"
#include "crypto/aes_ctr.hpp"
#include "crypto/aes_ctr_openmp.hpp"
#include "image/rgb_image.hpp"

#include <charconv>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string_view>
#include <system_error>
#include <vector>

namespace {

constexpr parallel_aes::aes::AES128::Key kDevelopmentKey{
    0x2b, 0x7e, 0x15, 0x16, 0x28, 0xae, 0xd2, 0xa6,
    0xab, 0xf7, 0x15, 0x88, 0x09, 0xcf, 0x4f, 0x3c,
};

constexpr parallel_aes::crypto::CounterBlock kDevelopmentCounter{
    0xf0, 0xf1, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7,
    0xf8, 0xf9, 0xfa, 0xfb, 0xfc, 0xfd, 0xfe, 0xff,
};

int parse_thread_count(std::string_view text) {
    int value = 0;
    const auto result = std::from_chars(text.data(), text.data() + text.size(), value);
    if (text.empty() || result.ec != std::errc{} ||
        result.ptr != text.data() + text.size() || value <= 0) {
        throw std::invalid_argument("thread_count must be a positive integer");
    }
    return value;
}

double elapsed_ms(
    std::chrono::steady_clock::time_point start,
    std::chrono::steady_clock::time_point finish) {
    return std::chrono::duration<double, std::milli>(finish - start).count();
}

double throughput_mib_s(std::size_t byte_count, double milliseconds) {
    constexpr double bytes_per_mib = 1024.0 * 1024.0;
    return milliseconds > 0.0
        ? (static_cast<double>(byte_count) / bytes_per_mib) / (milliseconds / 1000.0)
        : 0.0;
}

struct Comparison {
    std::size_t mismatched_bytes{};
    std::size_t mismatched_pixels{};
    long double mse{};
};

Comparison compare_rgb(
    const std::vector<std::uint8_t>& original,
    const std::vector<std::uint8_t>& recovered) {
    if (original.size() != recovered.size() || original.size() % 3U != 0U) {
        throw std::invalid_argument("RGB buffers have incompatible sizes");
    }
    Comparison comparison;
    long double squared_error_sum = 0.0L;
    for (std::size_t pixel = 0; pixel < original.size() / 3U; ++pixel) {
        bool pixel_mismatch = false;
        for (std::size_t channel = 0; channel < 3U; ++channel) {
            const std::size_t index = pixel * 3U + channel;
            const int difference =
                static_cast<int>(original[index]) - static_cast<int>(recovered[index]);
            squared_error_sum += static_cast<long double>(difference * difference);
            if (difference != 0) {
                ++comparison.mismatched_bytes;
                pixel_mismatch = true;
            }
        }
        if (pixel_mismatch) {
            ++comparison.mismatched_pixels;
        }
    }
    comparison.mse = original.empty()
        ? 0.0L
        : squared_error_sum / static_cast<long double>(original.size());
    return comparison;
}

void write_metrics(
    const std::filesystem::path& path,
    const std::filesystem::path& input_path,
    const parallel_aes::image::RGBImage& image,
    std::size_t block_count,
    int requested_threads,
    int actual_encryption_threads,
    int actual_decryption_threads,
    bool ciphertexts_identical,
    bool ciphertext_differs,
    const Comparison& comparison,
    double sequential_ms,
    double openmp_encryption_ms,
    double openmp_decryption_ms) {
    std::ofstream output(path, std::ios::trunc);
    if (!output) {
        throw std::runtime_error("cannot write demo metrics: " + path.string());
    }
    const double mse = static_cast<double>(comparison.mse);
    const double psnr = mse == 0.0
        ? std::numeric_limits<double>::infinity()
        : 10.0 * std::log10((255.0 * 255.0) / mse);
    output << std::setprecision(12)
           << "source_file=" << input_path.string() << '\n'
           << "source_format=PNG\n"
           << "width=" << image.width << '\n'
           << "height=" << image.height << '\n'
           << "channels=3\n"
           << "rgb_bytes=" << image.pixels.size() << '\n'
           << "aes_blocks=" << block_count << '\n'
           << "requested_threads=" << requested_threads << '\n'
           << "actual_encryption_threads=" << actual_encryption_threads << '\n'
           << "actual_decryption_threads=" << actual_decryption_threads << '\n'
           << "ciphertexts_identical=" << (ciphertexts_identical ? "true" : "false") << '\n'
           << "ciphertext_differs_from_plaintext=" << (ciphertext_differs ? "true" : "false") << '\n'
           << "mismatched_rgb_bytes=" << comparison.mismatched_bytes << '\n'
           << "mismatched_channel_values=" << comparison.mismatched_bytes << '\n'
           << "total_pixels=" << image.width * image.height << '\n'
           << "mismatched_pixels=" << comparison.mismatched_pixels << '\n'
           << "mse=" << mse << '\n'
           << "psnr=" << (std::isinf(psnr) ? "infinity" : std::to_string(psnr)) << '\n'
           << "sequential_time_ms=" << sequential_ms << '\n'
           << "openmp_encryption_time_ms=" << openmp_encryption_ms << '\n'
           << "openmp_decryption_time_ms=" << openmp_decryption_ms << '\n'
           << "sequential_throughput_mib_s="
           << throughput_mib_s(image.pixels.size(), sequential_ms) << '\n'
           << "openmp_encryption_throughput_mib_s="
           << throughput_mib_s(image.pixels.size(), openmp_encryption_ms) << '\n';
    if (!output) {
        throw std::runtime_error("cannot complete demo metrics: " + path.string());
    }
}

}  // namespace

int main(int argc, char* argv[]) {
    if (argc != 4) {
        std::cerr << "Usage: " << argv[0]
                  << " <input_png> <output_directory> <thread_count>\n";
        return 2;
    }

    try {
        const std::filesystem::path input_path = argv[1];
        const std::filesystem::path output_directory = argv[2];
        const int requested_threads = parse_thread_count(argv[3]);
        std::filesystem::create_directories(output_directory);

        const parallel_aes::image::RGBImage original =
            parallel_aes::image::load_png_rgb(input_path);
        original.validate();
        const std::size_t block_count =
            original.pixels.size() / parallel_aes::aes::AES128::block_size +
            (original.pixels.size() % parallel_aes::aes::AES128::block_size != 0U ? 1U : 0U);

        const parallel_aes::aes::AES128 aes(kDevelopmentKey);
        std::vector<std::uint8_t> ciphertext_sequential;
        const auto sequential_start = std::chrono::steady_clock::now();
        parallel_aes::crypto::aes_ctr_encrypt_sequential(
            original.pixels, ciphertext_sequential, aes, kDevelopmentCounter);
        const auto sequential_finish = std::chrono::steady_clock::now();

        std::vector<std::uint8_t> ciphertext_openmp;
        const auto openmp_start = std::chrono::steady_clock::now();
        const int actual_encryption_threads =
            parallel_aes::crypto::aes_ctr_encrypt_openmp(
                original.pixels,
                ciphertext_openmp,
                aes,
                kDevelopmentCounter,
                requested_threads);
        const auto openmp_finish = std::chrono::steady_clock::now();

        std::vector<std::uint8_t> recovered;
        const auto decryption_start = std::chrono::steady_clock::now();
        const int actual_decryption_threads =
            parallel_aes::crypto::aes_ctr_encrypt_openmp(
                ciphertext_openmp,
                recovered,
                aes,
                kDevelopmentCounter,
                requested_threads);
        const auto decryption_finish = std::chrono::steady_clock::now();

        const bool ciphertexts_identical =
            ciphertext_sequential == ciphertext_openmp;
        const bool ciphertext_differs = ciphertext_openmp != original.pixels;
        const Comparison comparison = compare_rgb(original.pixels, recovered);

        parallel_aes::image::write_png_rgb(
            output_directory / "original_rgb.png", original);
        parallel_aes::image::write_png_rgb(
            output_directory / "encrypted_rgb.png",
            {original.width, original.height, ciphertext_openmp});
        parallel_aes::image::write_png_rgb(
            output_directory / "recovered_rgb.png",
            {original.width, original.height, recovered});

        const double sequential_time = elapsed_ms(sequential_start, sequential_finish);
        const double openmp_time = elapsed_ms(openmp_start, openmp_finish);
        const double decryption_time = elapsed_ms(decryption_start, decryption_finish);
        write_metrics(
            output_directory / "rgb_demo_metrics.txt",
            input_path,
            original,
            block_count,
            requested_threads,
            actual_encryption_threads,
            actual_decryption_threads,
            ciphertexts_identical,
            ciphertext_differs,
            comparison,
            sequential_time,
            openmp_time,
            decryption_time);

        const bool recovery_pass = comparison.mismatched_bytes == 0U &&
            comparison.mismatched_pixels == 0U && comparison.mse == 0.0L;
        std::cout << "RGB AES-128-CTR image demonstration\n"
                  << "Source image: " << input_path.string() << '\n'
                  << "Source format: PNG\n"
                  << "Dimensions: " << original.width << " x " << original.height
                  << " x 3\n"
                  << "RGB byte layout: RGBRGBRGB... (3 bytes/pixel)\n"
                  << "RGB bytes: " << original.pixels.size() << '\n'
                  << "AES blocks: " << block_count << '\n'
                  << "Requested threads: " << requested_threads << '\n'
                  << "Actual encryption threads: " << actual_encryption_threads << '\n'
                  << "Actual decryption threads: " << actual_decryption_threads << '\n'
                  << "Sequential vs OpenMP ciphertext: "
                  << (ciphertexts_identical ? "PASS" : "FAIL") << '\n'
                  << "Ciphertext differs from plaintext: "
                  << (ciphertext_differs ? "PASS" : "FAIL") << '\n'
                  << "RGB pixel byte comparison: "
                  << (recovery_pass ? "PASS" : "FAIL") << '\n'
                  << "Mismatched RGB bytes: " << comparison.mismatched_bytes << '\n'
                  << "Mismatched pixels: " << comparison.mismatched_pixels << '\n'
                  << "Mismatched channel values: " << comparison.mismatched_bytes << '\n'
                  << "MSE: " << static_cast<double>(comparison.mse) << '\n'
                  << "PSNR: " << (comparison.mse == 0.0L ? "infinity" : "finite") << '\n'
                  << "DEMO TIMING — NOT FORMAL BENCHMARK RESULTS\n"
                  << std::fixed << std::setprecision(6)
                  << "Sequential AES time: " << sequential_time << " ms\n"
                  << "OpenMP AES time: " << openmp_time << " ms\n"
                  << "OpenMP decryption time: " << decryption_time << " ms\n"
                  << std::setprecision(3)
                  << "Sequential throughput: "
                  << throughput_mib_s(original.pixels.size(), sequential_time) << " MiB/s\n"
                  << "OpenMP throughput: "
                  << throughput_mib_s(original.pixels.size(), openmp_time) << " MiB/s\n"
                  << "Output directory: " << output_directory.string() << '\n'
                  << "WARNING: fixed development key/counter for academic reproducibility only; "
                     "never reuse a CTR key/counter sequence in production.\n";

        return ciphertexts_identical && ciphertext_differs && recovery_pass ? 0 : 1;
    } catch (const std::exception& error) {
        std::cerr << "RGB image demo failed: " << error.what() << '\n';
        return 1;
    }
}
