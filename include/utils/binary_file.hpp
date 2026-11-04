#pragma once

#include <cstdint>
#include <filesystem>
#include <vector>

namespace parallel_aes::utils {

[[nodiscard]] std::vector<std::uint8_t> read_binary_file(
    const std::filesystem::path& path);

void write_binary_file(
    const std::filesystem::path& path,
    const std::vector<std::uint8_t>& bytes);

}  // namespace parallel_aes::utils
