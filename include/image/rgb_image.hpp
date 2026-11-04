#pragma once

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <vector>

namespace parallel_aes::image {

// Interleaved, row-major, 8-bit RGB pixels:
// R0 G0 B0 R1 G1 B1 ... with exactly width * height * 3 bytes.
struct RGBImage {
    std::size_t width{};
    std::size_t height{};
    std::vector<std::uint8_t> pixels;

    [[nodiscard]] std::size_t expected_byte_count() const;
    void validate() const;
};

// Lightweight non-interlaced PNG decoder. Supported input layouts are
// 8-bit RGB, RGBA, grayscale, grayscale+alpha, and indexed color (1/2/4/8
// bits). Alpha is deliberately discarded because the project representation
// is always three-channel RGB.
[[nodiscard]] RGBImage load_png_rgb(const std::filesystem::path& path);

// Writes an 8-bit, non-interlaced, three-channel RGB PNG. Pixel bytes are
// preserved exactly; no normalization or color adjustment is performed.
void write_png_rgb(const std::filesystem::path& path, const RGBImage& image);

}  // namespace parallel_aes::image
