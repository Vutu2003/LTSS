#include "crypto/aes_ctr.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>

namespace parallel_aes::crypto {

CounterBlock make_counter(
    const CounterBlock& initial_counter,
    std::uint64_t block_index) noexcept {
    CounterBlock counter = initial_counter;
    std::uint64_t carry = block_index;

    // Add from the least-significant byte at index 15 toward index 0.
    for (std::size_t position = counter.size(); position > 0; --position) {
        const std::uint16_t sum = static_cast<std::uint16_t>(counter[position - 1]) +
                                  static_cast<std::uint16_t>(carry & 0xffU);
        counter[position - 1] = static_cast<std::uint8_t>(sum & 0xffU);
        carry = (carry >> 8U) + (sum >> 8U);
    }

    return counter;
}

void aes_ctr_encrypt_sequential(
    const std::vector<std::uint8_t>& input,
    std::vector<std::uint8_t>& output,
    const aes::AES128& aes,
    const CounterBlock& initial_counter) {
    constexpr std::size_t block_size = aes::AES128::block_size;
    const std::size_t block_count =
        input.size() / block_size + (input.size() % block_size != 0 ? 1U : 0U);

    if (block_count > std::numeric_limits<std::uint64_t>::max()) {
        throw std::length_error("AES-CTR input has too many blocks");
    }

    output.resize(input.size());

    for (std::size_t block_index = 0; block_index < block_count; ++block_index) {
        const std::size_t offset = block_index * block_size;
        const std::size_t bytes_in_block =
            std::min(block_size, input.size() - offset);
        const CounterBlock counter =
            make_counter(initial_counter, static_cast<std::uint64_t>(block_index));
        const aes::AES128::Block keystream = aes.encrypt_block(counter);

        for (std::size_t byte_index = 0; byte_index < bytes_in_block; ++byte_index) {
            output[offset + byte_index] = static_cast<std::uint8_t>(
                input[offset + byte_index] ^ keystream[byte_index]);
        }
    }
}

}  // namespace parallel_aes::crypto
