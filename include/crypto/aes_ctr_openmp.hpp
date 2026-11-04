#pragma once

#include "crypto/aes_ctr.hpp"

#include <cstdint>
#include <vector>

namespace parallel_aes::crypto {

// OpenMP AES-CTR transform using one independent AES block per loop iteration.
// Returns the actual team size used by the OpenMP runtime. The num_threads
// clause requests thread_count for this region without changing global OpenMP
// settings; runtime limits may still reduce the actual team size.
int aes_ctr_encrypt_openmp(
    const std::vector<std::uint8_t>& input,
    std::vector<std::uint8_t>& output,
    const aes::AES128& aes,
    const CounterBlock& initial_counter,
    int thread_count);

}  // namespace parallel_aes::crypto
