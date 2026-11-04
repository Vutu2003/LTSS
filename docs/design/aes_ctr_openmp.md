# OpenMP AES-128-CTR design

## 1. Objective

Milestone 3 adds V1, an OpenMP AES-128-CTR encryption implementation, while
preserving V0, `aes_ctr_encrypt_sequential()`, as the formal sequential
baseline. Both versions use the same AES-128 block cipher, `make_counter()`
logic, input/output semantics, development key, and initial counter.

The implementation targets correctness and explicit thread-level control. This
milestone performs only one-run timing sanity checks, not formal benchmarking.

## 2. Sequential baseline

V0 remains in `src/crypto/aes_ctr.cpp` with its existing signature:

```cpp
void aes_ctr_encrypt_sequential(
    const std::vector<std::uint8_t>& input,
    std::vector<std::uint8_t>& output,
    const aes::AES128& aes,
    const CounterBlock& initial_counter);
```

The sequential target does not link OpenMP. It remains the reference for direct
byte comparison and future `T_seq` measurements.

## 3. OpenMP function

V1 is implemented separately in `src/crypto/aes_ctr_openmp.cpp`:

```cpp
int aes_ctr_encrypt_openmp(
    const std::vector<std::uint8_t>& input,
    std::vector<std::uint8_t>& output,
    const aes::AES128& aes,
    const CounterBlock& initial_counter,
    int thread_count);
```

The return value is the actual OpenMP team size used. `thread_count` must be
positive or the function throws `std::invalid_argument`.

The function calculates `block_count`, validates its conversion to
`std::uint64_t`, and resizes `output` before entering the parallel region. Empty
input produces `block_count == 0` and an empty output without invalid offset or
remaining-byte arithmetic.

## 4. Parallel loop and directives

The actual OpenMP structure is:

```cpp
#pragma omp parallel num_threads(thread_count) default(none) \
    shared(input, output, aes, initial_counter, block_count, block_size, actual_team_size)
{
#pragma omp single
    actual_team_size = omp_get_num_threads();

#pragma omp for schedule(static)
    for (std::size_t block_index = 0;
         block_index < block_count;
         ++block_index) {
        const std::size_t offset = block_index * block_size;
        const std::size_t bytes_in_block =
            std::min(block_size, input.size() - offset);
        const CounterBlock counter =
            make_counter(initial_counter,
                         static_cast<std::uint64_t>(block_index));
        const aes::AES128::Block keystream = aes.encrypt_block(counter);

        for (std::size_t byte_index = 0;
             byte_index < bytes_in_block;
             ++byte_index) {
            output[offset + byte_index] = static_cast<std::uint8_t>(
                input[offset + byte_index] ^ keystream[byte_index]);
        }
    }
}
```

The `single` directive records team size once before work sharing. It has an
implicit barrier, after which the outer AES-CTR loop is distributed using
`schedule(static)`. No synchronization occurs around block encryption or
output writes.

## 5. Work decomposition

One work-sharing iteration processes one AES-CTR block:

```text
Counter_i   = Counter_0 + i
Keystream_i = AES_K(Counter_i)
Ciphertext_i = Plaintext_i XOR Keystream_i
```

AES rounds and the inner loop of at most 16 XOR operations remain sequential
within that iteration. The final partial block processes only the remaining
bytes, so output length equals input length without padding.

## 6. Thread-count control

The function uses `num_threads(thread_count)` for its own parallel region. This
explicit request takes precedence over `OMP_NUM_THREADS` for that region; it
does not call `omp_set_num_threads()` or change global runtime configuration.

The actual team can still be smaller because of OpenMP runtime constraints,
including dynamic team adjustment, `OMP_THREAD_LIMIT`, nesting rules, or system
resource limits. The `single` region captures `omp_get_num_threads()`, and the
CLI reports both requested and actual values.

## 7. Shared data

| Data | Access |
|---|---|
| `input` | Shared, read-only |
| `output` | Shared container with pre-sized storage |
| `aes` and expanded key | Shared, read-only |
| `initial_counter` | Shared, read-only |
| `block_count` | Shared, read-only |
| `block_size` | Shared, read-only compile-time value |
| `actual_team_size` | Shared; written once inside `single` |

`output` is resized before the parallel region. There is no `push_back()`,
`resize()`, `reserve()`, or other structural vector operation in the work loop.

## 8. Private data

These variables are declared inside the work-sharing loop and are automatically
private to each iteration:

- `block_index`;
- `offset`;
- `bytes_in_block`;
- `counter`;
- `keystream`; and
- `byte_index`.

`AES128::encrypt_block()` also creates a local `state`, round index, and helper
temporaries for every call. `make_counter()` creates local `counter`, `carry`,
`position`, and `sum` values. No shared temporary buffer exists.

## 9. Output write safety

Iteration `i` writes:

```text
[16*i, min(16*i + 15, input.size() - 1)]
```

For `i < j`:

```text
16*i + 15 < 16*(i + 1) <= 16*j
```

Therefore different iterations write disjoint byte ranges. The final partial
block writes a smaller subset of its already unique range. Every block index is
executed exactly once by the OpenMP work-sharing loop.

No mutex, atomic operation, lock, or `critical` section is required.

## 10. Counter independence

Every iteration calls:

```cpp
make_counter(initial_counter,
             static_cast<std::uint64_t>(block_index));
```

The function copies `initial_counter` and performs big-endian addition in local
storage. It does not use `Counter_(i-1)` or a shared incrementing counter, so
execution order cannot alter counter values.

## 11. Scheduling

The implementation uses `schedule(static)` because full AES blocks perform
nearly equal work, `block_count` is known, static assignment has low runtime
overhead, and contiguous regions support locality. It deliberately does not use
`dynamic`, `guided`, or `static,1`.

This is the initial implementation policy, not a claim that static scheduling
is universally optimal. Any schedule comparison belongs to a later controlled
benchmark.

## 12. Correctness verification

The OpenMP test executable checks input sizes:

```text
0, 1, 15, 16, 17, 31, 32, 33, 256, 4096, 65536 bytes
```

Each is compared byte-for-byte with the sequential output using requested
thread counts:

```text
1, 2, 4, 8, 16
```

Additional tests verify:

- empty input;
- output size equality;
- repeated-run determinism;
- equality across thread counts;
- OpenMP-to-OpenMP round trip;
- OpenMP-to-sequential round trip;
- rejection of zero and negative thread counts; and
- actual OpenMP team-size reporting.

The existing NIST, edge-size, counter, and sequential round-trip tests remain a
separate CTest target.

## 13. Build separation

`crypto_core` remains the non-OpenMP sequential library. The new
`crypto_core_omp` library links `crypto_core` to reuse AES and counter logic and
links `openmp_support` to receive OpenMP through `OpenMP::OpenMP_CXX`.

Only OpenMP targets receive `-fopenmp`. No `-march=native`, `-maes`, AES-NI
intrinsic, explicit SIMD, or external accelerated AES implementation is used.

## 14. Known limitations

- The CLI uses a fixed test/development key and counter for reproducible
  comparison, not secure key management.
- AES is a portable software implementation without AES-NI.
- One block is only 16 bytes, so OpenMP overhead can dominate small inputs.
- Static equal-sized work assignment may interact with heterogeneous P-cores
  and E-cores differently depending on affinity and runtime behavior.
- CTR provides confidentiality but no authentication or integrity protection.
- The current CLI reads the entire file into memory.

## 15. Relationship to future benchmarking

Milestone 3 records only one-run sanity timing to validate execution and thread
control. It does not establish scalability, an optimal thread count, speedup,
or efficiency.

The future benchmark framework must use warm-up, repeated runs, multiple input
sizes, raw result storage, summary statistics, controlled environment metadata,
and byte-for-byte correctness checks. The dedicated sequential implementation
remains the default `T_seq` baseline; OpenMP with one thread is a distinct
measurement that may include runtime overhead.
