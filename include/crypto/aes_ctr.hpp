#pragma once

#include "aes/aes128.hpp"

#include <cstdint>
#include <vector>

namespace parallel_aes::crypto {

using CounterBlock = aes::AES128::Block;

// Adds block_index to the complete 128-bit counter in big-endian byte order.
// Overflow wraps modulo 2^128, matching fixed-width counter arithmetic.
[[nodiscard]] CounterBlock make_counter(
    const CounterBlock& initial_counter,
    std::uint64_t block_index) noexcept;

// Sequential AES-CTR transform. Encryption and decryption are the same XOR
// operation, but this name identifies the Milestone 1 encryption baseline.
// output is resized to input.size(); input is never modified.
void aes_ctr_encrypt_sequential(
    const std::vector<std::uint8_t>& input,
    std::vector<std::uint8_t>& output,
    const aes::AES128& aes,
    const CounterBlock& initial_counter);

}  // namespace parallel_aes::crypto
