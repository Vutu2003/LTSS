#include "utils/binary_file.hpp"

#include <cstddef>
#include <fstream>
#include <limits>
#include <stdexcept>
#include <string>

namespace parallel_aes::utils {
namespace {

std::runtime_error file_error(
    const char* operation,
    const std::filesystem::path& path) {
    return std::runtime_error(
        std::string(operation) + " binary file: " + path.string());
}

}  // namespace

std::vector<std::uint8_t> read_binary_file(const std::filesystem::path& path) {
    std::ifstream input(path, std::ios::binary | std::ios::ate);
    if (!input) {
        throw file_error("Cannot open", path);
    }

    const std::streamoff file_size = input.tellg();
    if (file_size < 0) {
        throw file_error("Cannot determine size of", path);
    }
    const auto unsigned_file_size = static_cast<std::uintmax_t>(file_size);
    if (unsigned_file_size >
            static_cast<std::uintmax_t>(std::numeric_limits<std::size_t>::max()) ||
        unsigned_file_size >
            static_cast<std::uintmax_t>(std::numeric_limits<std::streamsize>::max())) {
        throw std::length_error("Binary file is too large for memory: " + path.string());
    }

    std::vector<std::uint8_t> bytes(static_cast<std::size_t>(file_size));
    input.seekg(0, std::ios::beg);
    if (!bytes.empty() &&
        !input.read(reinterpret_cast<char*>(bytes.data()),
                    static_cast<std::streamsize>(bytes.size()))) {
        throw file_error("Cannot read", path);
    }

    return bytes;
}

void write_binary_file(
    const std::filesystem::path& path,
    const std::vector<std::uint8_t>& bytes) {
    if (static_cast<std::uintmax_t>(bytes.size()) >
        static_cast<std::uintmax_t>(std::numeric_limits<std::streamsize>::max())) {
        throw std::length_error("Binary output is too large: " + path.string());
    }

    std::ofstream output(path, std::ios::binary | std::ios::trunc);
    if (!output) {
        throw file_error("Cannot open for writing", path);
    }

    if (!bytes.empty()) {
        output.write(reinterpret_cast<const char*>(bytes.data()),
                     static_cast<std::streamsize>(bytes.size()));
    }
    if (!output) {
        throw file_error("Cannot write", path);
    }
}

}  // namespace parallel_aes::utils
