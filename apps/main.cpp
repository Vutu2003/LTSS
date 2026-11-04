#include <iostream>

#ifdef _OPENMP
#include <omp.h>
#endif

namespace {

const char* openmp_version() {
#ifdef _OPENMP
    switch (_OPENMP) {
        case 202411:
            return "6.0";
        case 202111:
            return "5.2";
        case 202011:
            return "5.1";
        case 201811:
            return "5.0";
        case 201511:
            return "4.5";
        case 201307:
            return "4.0";
        case 201107:
            return "3.1";
        case 200805:
            return "3.0";
        case 200505:
            return "2.5";
        default:
            return "unknown specification date";
    }
#else
    return "unavailable";
#endif
}

}  // namespace

int main() {
    static_assert(__cplusplus >= 201703L, "This project requires C++17 or newer.");

    std::cout << "Parallel Image Encryption and Decryption using AES with OpenMP\n"
              << "Status: Milestone 6 - RGB Image Demonstration and End-to-End Validation\n"
              << "C++ standard: C++17 (__cplusplus=" << __cplusplus << ")\n";

#ifdef _OPENMP
    std::cout << "OpenMP available: yes\n"
              << "OpenMP version: " << openmp_version()
              << " (_OPENMP=" << _OPENMP << ")\n"
              << "OpenMP maximum threads: " << omp_get_max_threads() << '\n'
              << "Processors visible to OpenMP: " << omp_get_num_procs() << '\n';
#else
    std::cout << "OpenMP available: no\n";
#endif

    return 0;
}
