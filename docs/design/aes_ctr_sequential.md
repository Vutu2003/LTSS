# Sequential AES-128-CTR design

## Scope

Milestone 1 implements a deterministic, sequential encryption baseline. The
AES code is implemented locally from NIST FIPS 197; no third-party crypto code,
AES-NI, SIMD, or OpenMP loop is used.

## AES block encryption

```text
128-bit input block
        |
        v
Initial AddRoundKey
        |
        v
9 rounds: SubBytes -> ShiftRows -> MixColumns -> AddRoundKey
        |
        v
Final round: SubBytes -> ShiftRows -> AddRoundKey
        |
        v
128-bit output block
```

AES-128 uses a 128-bit key and 10 rounds. The constructor expands the key once
into 11 round keys (176 bytes). `encrypt_block()` copies its input into a local
state and only reads the stored expanded key; it does not mutate the AES object
or any global state.

## CTR mode

For block index `i`:

```text
Counter_i = Counter_0 + i
S_i       = AES_K(Counter_i)
C_i       = P_i XOR S_i
```

```text
Counter_i
    |
    v
 AES-128
    |
    v
Keystream_i ----+
                XOR ----> Ciphertext_i
Plaintext_i ----+
```

The 16-byte counter is interpreted as one unsigned 128-bit big-endian value:
byte 15 is least significant. Addition propagates carry toward byte 0 and wraps
modulo 2^128. `make_counter(initial_counter, block_index)` constructs any
counter directly, rather than mutating a shared counter.

CTR emits one keystream block per input block. A partial final input block XORs
only its available bytes with the corresponding keystream prefix. Therefore no
padding is needed and output length always equals input length. Applying the
same transform again with the same key and initial counter recovers the input.

## Future block-level parallelism

The future parallel loop can assign each block to a separate iteration because
the counter and output range for block `i` depend only on `i`.

Expected shared read-only values:

- expanded AES key;
- input byte buffer; and
- initial counter.

Expected private/per-iteration values:

- block index and byte offset;
- derived counter block;
- AES state and keystream block; and
- partial-block byte count and loop temporaries.

Each iteration will write to a disjoint output byte range. This structure avoids
counter dependencies and shared mutable cryptographic state. No OpenMP code is
present in the current sequential implementation.

## References

- [NIST FIPS 197, Advanced Encryption Standard](https://doi.org/10.6028/NIST.FIPS.197-upd1)
- [NIST SP 800-38A, Recommendation for Block Cipher Modes of Operation](https://doi.org/10.6028/NIST.SP.800-38A)
