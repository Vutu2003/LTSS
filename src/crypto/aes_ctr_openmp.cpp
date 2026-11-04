#include "crypto/aes_ctr_openmp.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>

#include <omp.h>

namespace parallel_aes::crypto {

int aes_ctr_encrypt_openmp(
    const std::vector<std::uint8_t>& input,
    std::vector<std::uint8_t>& output,
    const aes::AES128& aes,
    const CounterBlock& initial_counter,
    int thread_count) {
    if (thread_count <= 0) {
        throw std::invalid_argument("OpenMP thread count must be positive");
    }

    constexpr std::size_t block_size = aes::AES128::block_size;
    const std::size_t block_count =
        input.size() / block_size + (input.size() % block_size != 0 ? 1U : 0U);

    if (block_count > std::numeric_limits<std::uint64_t>::max()) {
        throw std::length_error("AES-CTR input has too many blocks");
    }

    output.resize(input.size());
    int actual_team_size = 1;

#pragma omp parallel num_threads(thread_count) default(none) \
    shared(input, output, aes, initial_counter, block_count, block_size, actual_team_size)
    {
#pragma omp single
        actual_team_size = omp_get_num_threads();

#pragma omp for schedule(static)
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

    return actual_team_size;
}

}  // namespace parallel_aes::crypto
