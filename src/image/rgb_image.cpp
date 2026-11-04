#include "image/rgb_image.hpp"

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <fstream>
#include <iterator>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

// The execution environment supplies the zlib runtime but not its development
// header. These are the stable public C ABI declarations used by PNG's zlib
// stream and CRC fields. No zlib internals are accessed.
extern "C" {
unsigned long compressBound(unsigned long source_length);
int compress2(
    unsigned char* destination,
    unsigned long* destination_length,
    const unsigned char* source,
    unsigned long source_length,
    int level);
int uncompress(
    unsigned char* destination,
    unsigned long* destination_length,
    const unsigned char* source,
    unsigned long source_length);
unsigned long crc32(
    unsigned long crc,
    const unsigned char* buffer,
    unsigned int length);
}

namespace parallel_aes::image {
namespace {

constexpr std::array<std::uint8_t, 8> kPngSignature{
    0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a,
};
constexpr int kZlibOk = 0;
constexpr int kZlibBestCompression = 9;

std::size_t checked_multiply(std::size_t left, std::size_t right) {
    if (left != 0 && right > std::numeric_limits<std::size_t>::max() / left) {
        throw std::overflow_error("image dimensions overflow size_t");
    }
    return left * right;
}

std::uint32_t read_u32_be(const std::uint8_t* bytes) {
    return (static_cast<std::uint32_t>(bytes[0]) << 24U) |
           (static_cast<std::uint32_t>(bytes[1]) << 16U) |
           (static_cast<std::uint32_t>(bytes[2]) << 8U) |
           static_cast<std::uint32_t>(bytes[3]);
}

void append_u32_be(std::vector<std::uint8_t>& output, std::uint32_t value) {
    output.push_back(static_cast<std::uint8_t>((value >> 24U) & 0xffU));
    output.push_back(static_cast<std::uint8_t>((value >> 16U) & 0xffU));
    output.push_back(static_cast<std::uint8_t>((value >> 8U) & 0xffU));
    output.push_back(static_cast<std::uint8_t>(value & 0xffU));
}

std::vector<std::uint8_t> read_file(const std::filesystem::path& path) {
    std::ifstream input(path, std::ios::binary);
    if (!input) {
        throw std::runtime_error("cannot open PNG input: " + path.string());
    }
    input.seekg(0, std::ios::end);
    const std::streamoff length = input.tellg();
    if (length < 0) {
        throw std::runtime_error("cannot determine PNG input size: " + path.string());
    }
    input.seekg(0, std::ios::beg);
    std::vector<std::uint8_t> bytes(static_cast<std::size_t>(length));
    if (!bytes.empty()) {
        input.read(
            reinterpret_cast<char*>(bytes.data()),
            static_cast<std::streamsize>(bytes.size()));
    }
    if (!input) {
        throw std::runtime_error("cannot read complete PNG input: " + path.string());
    }
    return bytes;
}

void write_file(
    const std::filesystem::path& path,
    const std::vector<std::uint8_t>& bytes) {
    std::ofstream output(path, std::ios::binary | std::ios::trunc);
    if (!output) {
        throw std::runtime_error("cannot open PNG output: " + path.string());
    }
    if (!bytes.empty()) {
        output.write(
            reinterpret_cast<const char*>(bytes.data()),
            static_cast<std::streamsize>(bytes.size()));
    }
    if (!output) {
        throw std::runtime_error("cannot write complete PNG output: " + path.string());
    }
}

std::uint8_t paeth_predictor(std::uint8_t left, std::uint8_t above, std::uint8_t upper_left) {
    const int left_value = left;
    const int above_value = above;
    const int upper_left_value = upper_left;
    const int prediction = left_value + above_value - upper_left_value;
    const int left_distance = std::abs(prediction - left_value);
    const int above_distance = std::abs(prediction - above_value);
    const int upper_left_distance = std::abs(prediction - upper_left_value);
    if (left_distance <= above_distance && left_distance <= upper_left_distance) {
        return left;
    }
    if (above_distance <= upper_left_distance) {
        return above;
    }
    return upper_left;
}

std::vector<std::uint8_t> unfilter_scanlines(
    const std::vector<std::uint8_t>& filtered,
    std::size_t height,
    std::size_t row_bytes,
    std::size_t filter_bytes_per_pixel) {
    const std::size_t stride = row_bytes + 1U;
    if (filtered.size() != checked_multiply(height, stride)) {
        throw std::runtime_error("PNG decompressed stream has an invalid length");
    }

    std::vector<std::uint8_t> output(checked_multiply(height, row_bytes));
    for (std::size_t row = 0; row < height; ++row) {
        const std::size_t source_start = row * stride;
        const std::size_t destination_start = row * row_bytes;
        const std::uint8_t filter = filtered[source_start];
        if (filter > 4U) {
            throw std::runtime_error("PNG uses an unknown scanline filter");
        }

        for (std::size_t column = 0; column < row_bytes; ++column) {
            const std::uint8_t source = filtered[source_start + 1U + column];
            const std::uint8_t left = column >= filter_bytes_per_pixel
                ? output[destination_start + column - filter_bytes_per_pixel]
                : 0U;
            const std::uint8_t above = row > 0
                ? output[destination_start - row_bytes + column]
                : 0U;
            const std::uint8_t upper_left = row > 0 && column >= filter_bytes_per_pixel
                ? output[destination_start - row_bytes + column - filter_bytes_per_pixel]
                : 0U;

            std::uint8_t reconstructed = source;
            if (filter == 1U) {
                reconstructed = static_cast<std::uint8_t>(source + left);
            } else if (filter == 2U) {
                reconstructed = static_cast<std::uint8_t>(source + above);
            } else if (filter == 3U) {
                reconstructed = static_cast<std::uint8_t>(
                    source + static_cast<std::uint8_t>(
                        (static_cast<unsigned int>(left) + above) / 2U));
            } else if (filter == 4U) {
                reconstructed = static_cast<std::uint8_t>(
                    source + paeth_predictor(left, above, upper_left));
            }
            output[destination_start + column] = reconstructed;
        }
    }
    return output;
}

void append_chunk(
    std::vector<std::uint8_t>& output,
    const std::array<std::uint8_t, 4>& type,
    const std::vector<std::uint8_t>& data) {
    if (data.size() > std::numeric_limits<std::uint32_t>::max()) {
        throw std::overflow_error("PNG chunk exceeds 32-bit length");
    }
    append_u32_be(output, static_cast<std::uint32_t>(data.size()));
    output.insert(output.end(), type.begin(), type.end());
    output.insert(output.end(), data.begin(), data.end());

    unsigned long checksum = crc32(0UL, nullptr, 0U);
    checksum = crc32(checksum, type.data(), static_cast<unsigned int>(type.size()));
    if (!data.empty()) {
        checksum = crc32(
            checksum, data.data(), static_cast<unsigned int>(data.size()));
    }
    append_u32_be(output, static_cast<std::uint32_t>(checksum));
}

}  // namespace

std::size_t RGBImage::expected_byte_count() const {
    return checked_multiply(checked_multiply(width, height), 3U);
}

void RGBImage::validate() const {
    if (width == 0 || height == 0) {
        throw std::invalid_argument("RGB image dimensions must be positive");
    }
    if (pixels.size() != expected_byte_count()) {
        throw std::invalid_argument("RGB buffer size is not width * height * 3");
    }
}

RGBImage load_png_rgb(const std::filesystem::path& path) {
    const std::vector<std::uint8_t> file = read_file(path);
    if (file.size() < kPngSignature.size() ||
        !std::equal(kPngSignature.begin(), kPngSignature.end(), file.begin())) {
        throw std::runtime_error("input is not a PNG file: " + path.string());
    }

    std::uint32_t width = 0;
    std::uint32_t height = 0;
    std::uint8_t bit_depth = 0;
    std::uint8_t color_type = 0;
    bool have_ihdr = false;
    bool have_iend = false;
    std::vector<std::uint8_t> palette;
    std::vector<std::uint8_t> compressed;

    std::size_t offset = kPngSignature.size();
    while (offset + 12U <= file.size()) {
        const std::uint32_t chunk_length = read_u32_be(file.data() + offset);
        offset += 4U;
        const std::array<std::uint8_t, 4> type{
            file[offset], file[offset + 1U], file[offset + 2U], file[offset + 3U],
        };
        offset += 4U;
        if (static_cast<std::size_t>(chunk_length) > file.size() - offset - 4U) {
            throw std::runtime_error("PNG chunk extends beyond end of file");
        }
        const std::uint8_t* data = file.data() + offset;
        const std::uint32_t stored_crc =
            read_u32_be(file.data() + offset + chunk_length);
        unsigned long calculated_crc = crc32(0UL, nullptr, 0U);
        calculated_crc = crc32(
            calculated_crc, type.data(), static_cast<unsigned int>(type.size()));
        if (chunk_length > 0U) {
            calculated_crc = crc32(calculated_crc, data, chunk_length);
        }
        if (stored_crc != static_cast<std::uint32_t>(calculated_crc)) {
            throw std::runtime_error("PNG chunk CRC validation failed");
        }

        const std::string chunk_name(type.begin(), type.end());
        if (chunk_name == "IHDR") {
            if (have_ihdr || chunk_length != 13U) {
                throw std::runtime_error("PNG has an invalid IHDR chunk");
            }
            width = read_u32_be(data);
            height = read_u32_be(data + 4U);
            bit_depth = data[8U];
            color_type = data[9U];
            if (width == 0U || height == 0U || data[10U] != 0U ||
                data[11U] != 0U || data[12U] != 0U) {
                throw std::runtime_error(
                    "PNG must use positive dimensions, standard compression/filtering, "
                    "and no interlace");
            }
            have_ihdr = true;
        } else if (chunk_name == "PLTE") {
            palette.assign(data, data + chunk_length);
        } else if (chunk_name == "IDAT") {
            if (!have_ihdr) {
                throw std::runtime_error("PNG IDAT appears before IHDR");
            }
            compressed.insert(compressed.end(), data, data + chunk_length);
        } else if (chunk_name == "IEND") {
            have_iend = true;
            offset += static_cast<std::size_t>(chunk_length) + 4U;
            break;
        } else if ((type[0] & 0x20U) == 0U) {
            throw std::runtime_error("unsupported critical PNG chunk: " + chunk_name);
        }
        offset += static_cast<std::size_t>(chunk_length) + 4U;
    }

    if (!have_ihdr || !have_iend || compressed.empty()) {
        throw std::runtime_error("PNG is missing IHDR, IDAT, or IEND");
    }

    std::size_t bits_per_pixel = 0;
    if (color_type == 0U && bit_depth == 8U) {
        bits_per_pixel = 8U;
    } else if (color_type == 2U && bit_depth == 8U) {
        bits_per_pixel = 24U;
    } else if (color_type == 3U &&
               (bit_depth == 1U || bit_depth == 2U ||
                bit_depth == 4U || bit_depth == 8U)) {
        bits_per_pixel = bit_depth;
        if (palette.empty() || palette.size() % 3U != 0U) {
            throw std::runtime_error("indexed PNG has no valid PLTE chunk");
        }
    } else if (color_type == 4U && bit_depth == 8U) {
        bits_per_pixel = 16U;
    } else if (color_type == 6U && bit_depth == 8U) {
        bits_per_pixel = 32U;
    } else {
        throw std::runtime_error(
            "unsupported PNG pixel layout; expected 8-bit RGB/RGBA/grayscale "
            "or 1/2/4/8-bit indexed color");
    }

    const std::size_t width_size = width;
    const std::size_t height_size = height;
    const std::size_t row_bits = checked_multiply(width_size, bits_per_pixel);
    const std::size_t row_bytes = (row_bits + 7U) / 8U;
    const std::size_t filtered_size = checked_multiply(height_size, row_bytes + 1U);
    if (filtered_size > std::numeric_limits<unsigned long>::max() ||
        compressed.size() > std::numeric_limits<unsigned long>::max()) {
        throw std::overflow_error("PNG stream exceeds zlib ABI length limits");
    }
    std::vector<std::uint8_t> filtered(filtered_size);
    unsigned long actual_size = static_cast<unsigned long>(filtered.size());
    const int status = uncompress(
        filtered.data(),
        &actual_size,
        compressed.data(),
        static_cast<unsigned long>(compressed.size()));
    if (status != kZlibOk || actual_size != filtered.size()) {
        throw std::runtime_error("zlib could not decompress the PNG image data");
    }

    const std::size_t filter_bytes_per_pixel = std::max<std::size_t>(1U, (bits_per_pixel + 7U) / 8U);
    const std::vector<std::uint8_t> decoded = unfilter_scanlines(
        filtered, height_size, row_bytes, filter_bytes_per_pixel);

    RGBImage image;
    image.width = width_size;
    image.height = height_size;
    image.pixels.resize(image.expected_byte_count());
    for (std::size_t y = 0; y < height_size; ++y) {
        const std::size_t row_start = y * row_bytes;
        for (std::size_t x = 0; x < width_size; ++x) {
            const std::size_t destination = (y * width_size + x) * 3U;
            if (color_type == 2U) {
                const std::size_t source = row_start + x * 3U;
                std::copy_n(decoded.begin() + static_cast<std::ptrdiff_t>(source), 3U,
                            image.pixels.begin() + static_cast<std::ptrdiff_t>(destination));
            } else if (color_type == 6U) {
                const std::size_t source = row_start + x * 4U;
                std::copy_n(decoded.begin() + static_cast<std::ptrdiff_t>(source), 3U,
                            image.pixels.begin() + static_cast<std::ptrdiff_t>(destination));
            } else if (color_type == 0U || color_type == 4U) {
                const std::size_t source = row_start + x * (color_type == 4U ? 2U : 1U);
                const std::uint8_t gray = decoded[source];
                image.pixels[destination] = gray;
                image.pixels[destination + 1U] = gray;
                image.pixels[destination + 2U] = gray;
            } else {
                const std::size_t bit_offset = x * bit_depth;
                const std::size_t byte_offset = row_start + bit_offset / 8U;
                const unsigned int shift = 8U - bit_depth -
                    static_cast<unsigned int>(bit_offset % 8U);
                const std::uint8_t mask = static_cast<std::uint8_t>((1U << bit_depth) - 1U);
                const std::size_t palette_index =
                    static_cast<std::size_t>((decoded[byte_offset] >> shift) & mask);
                const std::size_t palette_offset = palette_index * 3U;
                if (palette_offset + 2U >= palette.size()) {
                    throw std::runtime_error("PNG pixel references an invalid palette entry");
                }
                image.pixels[destination] = palette[palette_offset];
                image.pixels[destination + 1U] = palette[palette_offset + 1U];
                image.pixels[destination + 2U] = palette[palette_offset + 2U];
            }
        }
    }
    image.validate();
    return image;
}

void write_png_rgb(const std::filesystem::path& path, const RGBImage& image) {
    image.validate();
    if (image.width > std::numeric_limits<std::uint32_t>::max() ||
        image.height > std::numeric_limits<std::uint32_t>::max()) {
        throw std::overflow_error("PNG dimensions exceed 32-bit fields");
    }

    const std::size_t row_bytes = checked_multiply(image.width, 3U);
    std::vector<std::uint8_t> filtered(checked_multiply(image.height, row_bytes + 1U));
    for (std::size_t row = 0; row < image.height; ++row) {
        const std::size_t destination = row * (row_bytes + 1U);
        filtered[destination] = 0U;
        std::copy_n(
            image.pixels.begin() + static_cast<std::ptrdiff_t>(row * row_bytes),
            row_bytes,
            filtered.begin() + static_cast<std::ptrdiff_t>(destination + 1U));
    }
    if (filtered.size() > std::numeric_limits<unsigned long>::max()) {
        throw std::overflow_error("RGB buffer exceeds zlib ABI length limits");
    }
    const unsigned long bound = compressBound(static_cast<unsigned long>(filtered.size()));
    std::vector<std::uint8_t> compressed(static_cast<std::size_t>(bound));
    unsigned long compressed_size = bound;
    const int status = compress2(
        compressed.data(),
        &compressed_size,
        filtered.data(),
        static_cast<unsigned long>(filtered.size()),
        kZlibBestCompression);
    if (status != kZlibOk) {
        throw std::runtime_error("zlib could not compress the PNG image data");
    }
    compressed.resize(static_cast<std::size_t>(compressed_size));

    std::vector<std::uint8_t> output(kPngSignature.begin(), kPngSignature.end());
    std::vector<std::uint8_t> ihdr;
    append_u32_be(ihdr, static_cast<std::uint32_t>(image.width));
    append_u32_be(ihdr, static_cast<std::uint32_t>(image.height));
    ihdr.insert(ihdr.end(), {8U, 2U, 0U, 0U, 0U});
    append_chunk(output, {'I', 'H', 'D', 'R'}, ihdr);
    append_chunk(output, {'I', 'D', 'A', 'T'}, compressed);
    append_chunk(output, {'I', 'E', 'N', 'D'}, {});

    if (!path.parent_path().empty()) {
        std::filesystem::create_directories(path.parent_path());
    }
    write_file(path, output);
}

}  // namespace parallel_aes::image
