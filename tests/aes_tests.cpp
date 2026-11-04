#include "aes/aes128.hpp"
#include "crypto/aes_ctr.hpp"

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <functional>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace {

using parallel_aes::aes::AES128;
using parallel_aes::crypto::CounterBlock;

std::uint8_t hex_nibble(char value) {
    if (value >= '0' && value <= '9') {
        return static_cast<std::uint8_t>(value - '0');
    }
    if (value >= 'a' && value <= 'f') {
        return static_cast<std::uint8_t>(value - 'a' + 10);
    }
    if (value >= 'A' && value <= 'F') {
        return static_cast<std::uint8_t>(value - 'A' + 10);
    }
    throw std::invalid_argument("Invalid hexadecimal digit");
}

std::vector<std::uint8_t> bytes_from_hex(std::string_view hex) {
    if (hex.size() % 2 != 0) {
        throw std::invalid_argument("Hexadecimal input must contain whole bytes");
    }

    std::vector<std::uint8_t> bytes(hex.size() / 2);
    for (std::size_t index = 0; index < bytes.size(); ++index) {
        bytes[index] = static_cast<std::uint8_t>(
            (hex_nibble(hex[index * 2]) << 4U) | hex_nibble(hex[index * 2 + 1]));
    }
    return bytes;
}

template <std::size_t Size>
std::array<std::uint8_t, Size> array_from_hex(std::string_view hex) {
    const auto bytes = bytes_from_hex(hex);
    if (bytes.size() != Size) {
        throw std::invalid_argument("Hexadecimal input has the wrong array size");
    }

    std::array<std::uint8_t, Size> result{};
    std::copy(bytes.begin(), bytes.end(), result.begin());
    return result;
}

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

// NIST SP 800-38A, Appendix F.1.1, ECB-AES128.Encrypt, block 1.
// https://doi.org/10.6028/NIST.SP.800-38A
void test_aes_block_known_answer() {
    const auto key = array_from_hex<AES128::key_size>(
        "2b7e151628aed2a6abf7158809cf4f3c");
    const auto plaintext = array_from_hex<AES128::block_size>(
        "6bc1bee22e409f96e93d7e117393172a");
    const auto expected = array_from_hex<AES128::block_size>(
        "3ad77bb40d7a3660a89ecaf32466ef97");

    const AES128 aes(key);
    require(aes.encrypt_block(plaintext) == expected,
            "AES-128 block output differs from NIST vector");
}

// NIST SP 800-38A, Appendix F.5.1, CTR-AES128.Encrypt.
// https://doi.org/10.6028/NIST.SP.800-38A
void test_aes_ctr_known_answer() {
    const auto key = array_from_hex<AES128::key_size>(
        "2b7e151628aed2a6abf7158809cf4f3c");
    const auto counter = array_from_hex<AES128::block_size>(
        "f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff");
    const auto plaintext = bytes_from_hex(
        "6bc1bee22e409f96e93d7e117393172a"
        "ae2d8a571e03ac9c9eb76fac45af8e51"
        "30c81c46a35ce411e5fbc1191a0a52ef"
        "f69f2445df4f9b17ad2b417be66c3710");
    const auto expected = bytes_from_hex(
        "874d6191b620e3261bef6864990db6ce"
        "9806f66b7970fdff8617187bb9fffdff"
        "5ae4df3edbd5d35e5b4f09020db03eab"
        "1e031dda2fbe03d1792170a0f3009cee");

    const AES128 aes(key);
    std::vector<std::uint8_t> encrypted;
    parallel_aes::crypto::aes_ctr_encrypt_sequential(
        plaintext, encrypted, aes, counter);
    require(encrypted == expected,
            "AES-128-CTR output differs from NIST vector");
}

void test_edge_sizes() {
    constexpr std::array<std::size_t, 8> sizes{0, 1, 15, 16, 17, 31, 32, 33};
    AES128::Key key{};
    CounterBlock counter{};
    for (std::size_t index = 0; index < key.size(); ++index) {
        key[index] = static_cast<std::uint8_t>(index * 7U + 3U);
        counter[index] = static_cast<std::uint8_t>(0xa0U + index);
    }
    const AES128 aes(key);

    for (const std::size_t size : sizes) {
        std::vector<std::uint8_t> input(size);
        for (std::size_t index = 0; index < size; ++index) {
            input[index] = static_cast<std::uint8_t>((index * 29U + size) & 0xffU);
        }

        std::vector<std::uint8_t> first;
        std::vector<std::uint8_t> second;
        parallel_aes::crypto::aes_ctr_encrypt_sequential(input, first, aes, counter);
        parallel_aes::crypto::aes_ctr_encrypt_sequential(input, second, aes, counter);
        require(first.size() == input.size(),
                "CTR output size mismatch at edge size " + std::to_string(size));
        require(first == second,
                "CTR output is not deterministic at edge size " + std::to_string(size));
    }
}

void test_round_trip() {
    AES128::Key key{};
    CounterBlock counter{};
    counter.back() = 0xf8;
    for (std::size_t index = 0; index < key.size(); ++index) {
        key[index] = static_cast<std::uint8_t>(0xffU - index * 5U);
    }

    std::vector<std::uint8_t> plaintext(1009);
    for (std::size_t index = 0; index < plaintext.size(); ++index) {
        plaintext[index] = static_cast<std::uint8_t>((index * 41U + 11U) & 0xffU);
    }

    const AES128 aes(key);
    std::vector<std::uint8_t> ciphertext;
    std::vector<std::uint8_t> recovered;
    parallel_aes::crypto::aes_ctr_encrypt_sequential(
        plaintext, ciphertext, aes, counter);
    parallel_aes::crypto::aes_ctr_encrypt_sequential(
        ciphertext, recovered, aes, counter);
    require(recovered == plaintext, "CTR round trip did not recover the input");
}

void test_big_endian_counter() {
    CounterBlock initial{};
    initial[13] = 0x12;
    initial[14] = 0xff;
    initial[15] = 0xfe;

    const CounterBlock plus_one =
        parallel_aes::crypto::make_counter(initial, 1);
    require(plus_one[13] == 0x12 && plus_one[14] == 0xff &&
                plus_one[15] == 0xff,
            "Counter + 1 is not big-endian");

    const CounterBlock plus_two =
        parallel_aes::crypto::make_counter(initial, 2);
    require(plus_two[13] == 0x13 && plus_two[14] == 0x00 &&
                plus_two[15] == 0x00,
            "Counter carry is not big-endian");
}

bool run_test(const char* name, const std::function<void()>& test) {
    try {
        test();
        std::cout << "[PASS] " << name << '\n';
        return true;
    } catch (const std::exception& error) {
        std::cerr << "[FAIL] " << name << ": " << error.what() << '\n';
        return false;
    }
}

}  // namespace

int main() {
    bool all_passed = true;
    all_passed &= run_test("AES block known-answer test", test_aes_block_known_answer);
    all_passed &= run_test("AES-CTR known-answer test", test_aes_ctr_known_answer);
    all_passed &= run_test("edge-size tests", test_edge_sizes);
    all_passed &= run_test("round-trip test", test_round_trip);
    all_passed &= run_test("big-endian counter test", test_big_endian_counter);
    return all_passed ? 0 : 1;
}
