#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace parallel_aes::aes {

// AES-128 block encryption as specified by NIST FIPS 197.
// The expanded key is immutable after construction, so encrypt_block() may be
// called concurrently in a future parallel implementation.
class AES128 {
public:
    static constexpr std::size_t block_size = 16;
    static constexpr std::size_t key_size = 16;
    static constexpr std::size_t rounds = 10;

    using Block = std::array<std::uint8_t, block_size>;
    using Key = std::array<std::uint8_t, key_size>;

    explicit AES128(const Key& key) noexcept;

    [[nodiscard]] Block encrypt_block(const Block& input) const noexcept;

private:
    static constexpr std::size_t expanded_key_size = block_size * (rounds + 1);
    std::array<std::uint8_t, expanded_key_size> round_keys_{};
};

}  // namespace parallel_aes::aes
