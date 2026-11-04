#include "aes/aes128.hpp"
#include "crypto/aes_ctr.hpp"
#include "crypto/aes_ctr_openmp.hpp"
#include "image/rgb_image.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <filesystem>
#include <functional>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

using parallel_aes::aes::AES128;
using parallel_aes::crypto::CounterBlock;
using parallel_aes::image::RGBImage;

constexpr AES128::Key kTestKey{
    0x2b, 0x7e, 0x15, 0x16, 0x28, 0xae, 0xd2, 0xa6,
    0xab, 0xf7, 0x15, 0x88, 0x09, 0xcf, 0x4f, 0x3c,
};

constexpr CounterBlock kTestCounter{
    0xf0, 0xf1, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7,
    0xf8, 0xf9, 0xfa, 0xfb, 0xfc, 0xfd, 0xfe, 0xff,
};

constexpr std::array<int, 5> kThreadCounts{1, 2, 4, 8, 16};

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

RGBImage make_image() {
    RGBImage image;
    image.width = 64;
    image.height = 64;
    image.pixels.resize(image.expected_byte_count());
    for (std::size_t index = 0; index < image.pixels.size(); ++index) {
        image.pixels[index] = static_cast<std::uint8_t>(
            (index * 37U + (index / 3U) * 11U + 19U) & 0xffU);
    }
    image.validate();
    return image;
}

void test_png_rgb_round_trip() {
    const RGBImage original = make_image();
    const std::filesystem::path path =
        std::filesystem::temp_directory_path() / "parallel_aes_rgb_image_test.png";
    parallel_aes::image::write_png_rgb(path, original);
    const RGBImage decoded = parallel_aes::image::load_png_rgb(path);
    std::filesystem::remove(path);
    require(decoded.width == original.width, "PNG round trip changed width");
    require(decoded.height == original.height, "PNG round trip changed height");
    require(decoded.pixels == original.pixels, "PNG round trip changed RGB pixels");
}

void test_rgb_crypto_pipeline() {
    const RGBImage original = make_image();
    const AES128 aes(kTestKey);
    std::vector<std::uint8_t> sequential;
    parallel_aes::crypto::aes_ctr_encrypt_sequential(
        original.pixels, sequential, aes, kTestCounter);
    require(sequential.size() == original.pixels.size(), "ciphertext size mismatch");

    for (const int requested : kThreadCounts) {
        std::vector<std::uint8_t> parallel;
        const int actual = parallel_aes::crypto::aes_ctr_encrypt_openmp(
            original.pixels, parallel, aes, kTestCounter, requested);
        require(actual > 0 && actual <= requested, "invalid actual OpenMP team size");
        require(parallel == sequential,
                "RGB sequential/OpenMP ciphertext mismatch at " +
                    std::to_string(requested) + " threads");

        std::vector<std::uint8_t> recovered;
        parallel_aes::crypto::aes_ctr_encrypt_openmp(
            parallel, recovered, aes, kTestCounter, requested);
        require(recovered == original.pixels,
                "RGB recovery mismatch at " + std::to_string(requested) + " threads");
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
    all_passed &= run_test("PNG RGB byte-exact round trip", test_png_rgb_round_trip);
    all_passed &= run_test("RGB sequential/OpenMP pipeline", test_rgb_crypto_pipeline);
    return all_passed ? 0 : 1;
}
