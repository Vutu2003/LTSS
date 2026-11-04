# Milestone 2 — AES-CTR Parallelization Analysis

## 1. Objective

This document analyzes how the existing sequential AES-128-CTR implementation
can later be parallelized safely with OpenMP. It is based on the current source
code, especially `aes_ctr_encrypt_sequential()` in `src/crypto/aes_ctr.cpp` and
`AES128::encrypt_block()` in `src/aes/aes128.cpp`.

Milestone 2 is analysis only. No OpenMP encryption loop, parallel executable,
thread-count experiment, or performance result is introduced here. The
sequential implementation remains unchanged as the `T_seq` baseline.

## 2. Sequential AES-CTR loop

The computational loop currently appears in
`parallel_aes::crypto::aes_ctr_encrypt_sequential()`. Its actual structure is:

```cpp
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
```

Before this loop, `block_count` is computed and validated, then
`output.resize(input.size())` establishes the final output storage. The resize
must remain outside a future parallel region because concurrent structural
modification of a `std::vector` would be unsafe.

## 3. Parallelization opportunity

One future OpenMP iteration should process one AES-CTR block:

```text
block_index
    -> offset = block_index * 16
    -> counter = initial_counter + block_index
    -> keystream = AES_K(counter)
    -> XOR up to 16 input bytes into the corresponding output range
```

The future work-sharing loop is the outer `block_index` loop. The inner
`byte_index` loop contains at most 16 XOR operations, so parallelizing it would
create more overhead than useful work. The AES round loop inside
`AES128::encrypt_block()` must also remain sequential: its rounds transform one
state in order, so each round consumes the previous round's state. Parallelism
exists across many independent CTR blocks, not across the rounds of one block.

## 4. Data-dependency analysis

Let the input contain `N` bytes and let iteration `i` own this range:

```text
start_i = 16 * i
end_i   = min(start_i + 15, N - 1)
R_i     = [start_i, end_i]
```

For any valid iterations `i < j`:

```text
end_i <= 16*i + 15
      <  16*(i + 1)
      <= 16*j
      =  start_j
```

Therefore `R_i` and `R_j` do not overlap. For a final partial block,
`end_i < start_i + 15`, which only makes its range smaller and does not change
the proof.

### 4.1 RAW — Read After Write

There is no RAW dependency between blocks. Iteration `j` does not read output
produced by iteration `i`. Both iterations read `input`, `initial_counter`, and
the AES expanded key, none of which is written during the loop.

The generated counter is also independent:

```text
counter_i = make_counter(initial_counter, i)
```

It does not read `counter_(i-1)` or any result from another iteration.

### 4.2 WAR — Write After Read

There is no WAR dependency between blocks. The shared data that iterations
read—`input`, `aes`, `initial_counter`, `block_count`, and `block_size`—is not
written by any iteration. The output bytes are written but never read by the
CTR processing loop.

### 4.3 WAW — Write After Write

There is no WAW dependency when every `block_index` executes exactly once.
Iteration `i` writes only `output[R_i]`, and the range proof above shows that
`R_i` and `R_j` are disjoint for `i != j`.

| Dependency between blocks | Present? | Reason |
|---|---|---|
| RAW | No | No iteration reads another iteration's output |
| WAR | No | Shared input/key/counter data is never written |
| WAW | No | Output byte ranges are pairwise disjoint |

## 5. Loop-carried dependency analysis

The AES-CTR block-processing loop has no loop-carried data dependency.

The logical sequence of indices `0, 1, 2, ...` defines counter values and output
positions, but it does not require chronological execution in that order.
Block `i + 1` is derived from `initial_counter` plus its own index, rather than
from the mutable result of block `i`. Consequently, iterations can execute in
any order and still produce the same bytes at the same output positions.

The AES round loop is different: round `r + 1` operates on the state produced
by round `r`, so that inner algorithm contains a true sequential dependency and
is intentionally not the OpenMP work-sharing level.

## 6. Shared and private data

The table uses the exact current names where possible.

| Variable or data | Expected OpenMP scope | Reason |
|---|---|---|
| `input` | shared, read-only | All iterations read it; each reads its assigned range |
| `output` container/storage | shared | Storage is sized before the loop; iterations write disjoint elements |
| `aes` / `aes.round_keys_` | shared, read-only | `encrypt_block()` is `const` and does not change the expanded key |
| `initial_counter` | shared, read-only | Every counter is derived from the same immutable starting value |
| `block_count` | shared, read-only | Fixed loop bound computed before the loop |
| `block_size` | compile-time constant | `AES128::block_size` is `static constexpr` and equals 16 |
| `block_index` | private | OpenMP work-sharing iteration variable |
| `offset` | private | Local value derived from `block_index` |
| `bytes_in_block` | private | Local value for the current full or partial block |
| `counter` | private | Local `CounterBlock` returned for one iteration |
| `keystream` | private | Local AES output for one iteration |
| `byte_index` | private | Local inner-loop index |
| `state` in `encrypt_block()` | private per call | Local copy of the counter block |
| `round` in `encrypt_block()` | private per call | Local AES round-loop index |
| `counter`, `carry`, `position`, `sum` in `make_counter()` | private per call | Automatic local values for one counter calculation |
| `original`, `column`, `a0`–`a3` in AES helpers | private per call | Automatic local AES transformation state |
| `kSBox`, `kRoundConstants` | shared, read-only | Namespace-scope `constexpr` lookup data |

The `output` vector is not private. Its object and backing allocation are shared,
while ownership of byte ranges is logically partitioned by `block_index`.
Concurrent element writes are safe only while no thread resizes, reserves,
reassigns, or otherwise structurally modifies the vector.

## 7. AES thread safety

`AES128` contains one data member, `round_keys_`, a 176-byte `std::array`.
The constructor computes it once. During encryption:

- `AES128::encrypt_block(const Block& input) const noexcept` is a `const` method;
- `Block state = input` creates per-call mutable state;
- `round` is local to the invocation;
- `sub_bytes()`, `shift_rows()`, `mix_columns()`, and `add_round_key()` mutate
  only the supplied local `state`;
- `add_round_key()` reads `round_keys_` but never modifies it;
- `kSBox` and `kRoundConstants` are immutable `constexpr` arrays; and
- no static mutable or global mutable cryptographic state exists.

This conclusion is based on the method bodies, not only on the `const`
qualifier. One fully constructed `AES128` object can be shared for concurrent
read-only calls to `encrypt_block()`, provided no other thread assigns to or
destroys that object at the same time.

## 8. Counter independence

`make_counter()` copies `initial_counter` into its local `counter`, places
`block_index` into local `carry`, and performs big-endian addition from byte 15
toward byte 0. Each invocation uses its own automatic variables and returns its
own `CounterBlock` value.

This direct calculation supports out-of-order execution:

```text
counter_0 = initial_counter + 0
counter_7 = initial_counter + 7
counter_2 = initial_counter + 2
```

All results are identical regardless of execution order. By contrast, an
implementation using `shared_counter++` would create a read-modify-write race.
A lock, atomic operation, or ordered region would then be required to preserve
uniqueness, adding synchronization and serializing part of the hot loop. The
current indexed design avoids that problem entirely.

## 9. Output memory safety

The future parallel loop may share `output` because it writes elements, not the
vector's metadata. Iteration `block_index` writes:

```text
output[offset + byte_index]
offset = block_index * 16
0 <= byte_index < bytes_in_block <= 16
```

Because each valid `block_index` is executed exactly once and maps to a unique
range, no two threads access the same output byte. The container must be resized
once before entering the parallel loop and must not be structurally modified
until the loop completes. Under those conditions, no mutex, atomic, lock, or
`critical` section is required.

## 10. Race-condition analysis

| Potential source | Race? | Reason |
|---|---:|---|
| AES expanded key `round_keys_` | No | Constructed before the loop and read-only during encryption |
| `kSBox`, `kRoundConstants` | No | Immutable `constexpr` arrays |
| `input` bytes | No | Read-only |
| `output` vector metadata | No, under the proposed design | Resized before the parallel loop and unchanged inside it |
| `output` byte storage | No, if block ranges are disjoint | Each iteration writes a unique byte range |
| `initial_counter` | No | Read-only |
| `counter` temporary | No | Private automatic variable |
| `keystream` temporary | No | Private automatic variable |
| AES `state` and helper temporaries | No | Local to each `encrypt_block()` invocation |
| `block_index` | No | OpenMP loop-private iteration variable |
| `offset`, `bytes_in_block`, `byte_index` | No | Declared inside one iteration |

Variables that could become races if a future implementation moved them outside
the parallel loop without an explicit `private`/`firstprivate` treatment include
`offset`, `bytes_in_block`, `counter`, `keystream`, and `byte_index`. Moving
`state` to shared storage inside `AES128` would likewise make block encryption
unsafe. Resizing `output` or using a shared mutable counter within the loop
would introduce actual races and must be avoided.

## 11. False sharing

The observed machine reports a 64-byte L1 data-cache line, while one AES block
produces 16 output bytes. Four adjacent AES blocks therefore fit in one typical
cache line. Two threads can write different bytes correctly yet still cause the
same cache line to move between their private caches. This cache-coherence
effect is false sharing.

False sharing affects performance, not correctness. No ciphertext padding or
layout change is justified at this stage. `schedule(static)` without a tiny
cyclic chunk is the initial preference because runtimes commonly assign
contiguous iteration regions to threads. Most cache lines then belong to one
thread; sharing is mainly possible at chunk boundaries. Highly interleaved
assignment such as `schedule(static, 1)`, or fine-grained dynamic scheduling,
could make neighboring blocks repeatedly belong to different threads.

The actual magnitude must be measured. It may be small relative to software
AES computation, and a compiler/runtime can choose implementation details that
affect placement and scheduling.

## 12. OpenMP work decomposition

Conceptual input:

```text
B0 B1 B2 B3 B4 B5 B6 B7 B8 B9 B10 B11 B12 B13 B14 B15
```

Conceptual example for four threads with contiguous static distribution:

```text
Thread 0: B0  B1  B2  B3
Thread 1: B4  B5  B6  B7
Thread 2: B8  B9  B10 B11
Thread 3: B12 B13 B14 B15
```

This is an explanatory example, not a guarantee of exact runtime chunk
boundaries. Actual distribution depends on loop bounds, team size, OpenMP
runtime, and scheduling parameters.

```text
Shared:
    input
    output container and pre-sized storage
    aes / expanded key
    initial_counter
    block_count

Private per iteration:
    block_index
    offset
    bytes_in_block
    counter
    keystream
    byte_index
    AES local state and helper temporaries
```

## 13. Scheduling strategy

The initial proposal is:

```cpp
#pragma omp parallel for schedule(static)
```

Reasons:

- every full block performs one counter calculation, one AES-128 encryption,
  and 16 XOR operations;
- `block_count` is known before the loop;
- the workload is regular and predictable;
- static scheduling has low runtime assignment overhead; and
- contiguous chunks are favorable for input/output locality and may limit
  cache-line ownership movement.

Static scheduling is a hypothesis, not an experimentally established optimum.
The hybrid CPU, runtime implementation, affinity policy, dataset size, and
compiler behavior can influence the result. Later benchmarks must compare
policies only if schedule selection becomes an explicit research question.

## 14. Load balancing

All full blocks execute essentially the same work:

```text
big-endian counter generation
+ one 10-round AES-128 block encryption
+ 16 byte-wise XOR operations
```

Only the last block can contain fewer than 16 XOR operations. It still performs
counter generation and one full AES block encryption, so its cost differs only
slightly. One partial block has negligible balancing impact for a sufficiently
large number of blocks.

Equal iteration counts do not necessarily mean equal execution times on a
hybrid P-core/E-core processor. Thread placement and heterogeneous core speeds
may produce imbalance even when algorithmic work is uniform.

## 15. Parallel granularity

The natural correctness unit is one 16-byte AES-CTR block. This gives many
independent iterations, but the useful work per iteration is small. A parallel
region has fixed costs for team creation, work distribution, barriers, and
runtime bookkeeping. Even with static batching, loop-control overhead matters
when `block_count` is small.

Consequences:

- very small inputs may run more slowly in parallel than sequentially;
- larger inputs provide more blocks over which fixed costs can be amortized;
- a minimum useful parallel input size may exist; and
- input size must be an experimental variable in later benchmarks.

No manual block grouping is introduced in this analysis milestone. The first
OpenMP implementation should preserve the simple one-block iteration mapping,
then let measurements identify whether coarser grouping is justified.

## 16. Expected scalability

No exact speedup or fastest thread count is predicted. Factors that may limit
scaling include:

- OpenMP team creation and end-of-loop synchronization;
- scheduling and loop-control overhead;
- memory bandwidth for reading input and writing output;
- cache capacity, locality, and false sharing;
- the Intel Core i5-13400F hybrid P-core/E-core organization;
- hardware-thread sharing on some cores;
- thread affinity and operating-system scheduling;
- finite input size and insufficient blocks per thread;
- sequential setup and output allocation;
- key expansion outside the hot loop;
- per-block counter-generation overhead; and
- compiler optimization and code-generation choices.

The observed target has 10 physical cores and 16 logical processors. Planned
future thread counts are 1, 2, 4, 8, and 16, but their relative performance must
be measured rather than assumed.

## 17. Amdahl's Law

For parallel fraction `f` and `p` workers, the theoretical speedup is:

```text
S(p) = 1 / ((1 - f) + f/p)
```

AES-CTR block processing provides a large parallelizable region, but the full
program also includes file reading, vector allocation, AES object construction,
key expansion, timing setup, and output writing. These sequential components
bound whole-program speedup.

The current CLI places input I/O, output allocation, AES construction/key
expansion, and output I/O outside its timed interval. Formal compute benchmarks
should retain a clearly defined encryption-only region, while any whole-program
measurements should be labeled separately. No value for `f` is assumed here.

## 18. Hardware considerations

The current AES is a portable software implementation. CMake does not enable
`-maes` or architecture-specific flags, and the source does not use AES-NI or
explicit SIMD intrinsics. This keeps block computation visible and isolates
thread-level OpenMP effects for the first experiment.

A later, explicitly controlled AES-NI experiment could reduce work per block
substantially. If that occurs, memory bandwidth, scheduling cost, and OpenMP
overhead may become larger fractions of total time. Hardware AES acceleration
must therefore remain a separate experimental variable rather than silently
changing the baseline.

The i5-13400F is a hybrid processor. P-cores and E-cores need not complete equal
iteration counts at the same rate, and logical threads can share core resources.
Future experiments should record thread count, affinity/environment settings,
compiler flags, input size, and system conditions.

## 19. Correctness strategy

For identical plaintext, AES key, and initial counter, Milestone 3 must satisfy:

```text
ciphertext_sequential == ciphertext_openmp
```

Equality must be byte-for-byte for empty, partial-block, full-block, and
multi-block inputs. The existing NIST AES block and CTR known-answer tests,
edge sizes `0, 1, 15, 16, 17, 31, 32, 33`, big-endian counter carry test, and
round-trip test must remain available.

The parallel-specific tests should compare the future implementation against
`aes_ctr_encrypt_sequential()` over multiple input sizes and thread counts.
Round-trip testing should also be preserved, but it does not replace direct
sequential-versus-parallel ciphertext comparison.

## 20. Future benchmark metrics

Later milestones should record:

### Execution time

```text
T_seq = dedicated sequential encryption time
T_p   = OpenMP encryption time with p threads
```

### Speedup

```text
S(p) = T_seq / T_p
```

### Parallel efficiency

```text
E(p) = S(p) / p
```

### Throughput

```text
Throughput = data size in MiB / encryption time in seconds
```

An OpenMP build executed with one thread is not automatically equivalent to the
dedicated sequential baseline. It may still incur runtime, scheduling, barrier,
or code-generation overhead. Formal speedup should use the current sequential
implementation unless a later methodology explicitly defines and justifies a
different baseline.

No performance measurements, speedup values, efficiencies, CSV files, or plots
are produced in Milestone 2.

## 21. Proposed OpenMP pseudocode

The following is design pseudocode only and has not been inserted into source:

```cpp
output.resize(input.size());

#pragma omp parallel for schedule(static)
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
```

Milestone 3 should decide whether to rely on OpenMP's implicit sharing rules or
use clauses such as `default(none)` for auditability. Any chosen clauses must
match the data classification above.

## 22. Conclusion

The outer `block_index` loop in `aes_ctr_encrypt_sequential()` is directly
parallelizable at block granularity. It has no inter-block RAW, WAR, WAW, or
loop-carried dependency. Counters are independently derived, AES state is local
to each call, and output writes occupy disjoint byte ranges.

The initial design recommendation is block-level `schedule(static)` with the
input, pre-sized output container, immutable AES object, initial counter, and
loop bound shared. All iteration-derived values remain private. Correctness must
be established before benchmarking, and performance assumptions—especially on
the hybrid target CPU—must be verified experimentally in later milestones.

Hardware description corrected on 2026-10-05 to Intel Core i5-13400F based on user confirmation and local lscpu/procfs verification (10 physical cores, 16 logical CPUs). Original benchmark metadata is preserved unchanged; benchmark values were not modified. See docs/report/report_sources.md.
