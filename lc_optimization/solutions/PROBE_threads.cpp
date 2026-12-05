// Thread/core probe for Library Checker.
// Reads T (ignored), does a FIXED amount of CPU work, then exits.
// argv[0]-independent: work per thread = WORK; threads = PROBE_THREADS (compile-time).
#include <cstdio>
#include <cstdint>
#include <thread>
#include <vector>

static constexpr uint64_t WORK = 400000000ULL;  // 4e8 dependent ops per thread

static uint64_t spin(uint64_t n) {
    uint64_t x = 0x9E3779B97F4A7C15ULL;
    for (uint64_t i = 0; i < n; ++i) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; }
    return x;
}

int main(int argc, char** argv) {
    int nt = 1;
    if (argc > 1) { int v = 0; for (const char* p = argv[1]; *p; ++p) v = v * 10 + (*p - '0'); if (v > 0 && v < 9) nt = v; }
    std::vector<std::thread> th;
    uint64_t acc = 0;
    for (int i = 0; i < nt; ++i) th.emplace_back([&acc]{ acc += spin(WORK); });
    for (auto& t : th) t.join();
    std::printf("%llu\n", (unsigned long long)(acc & 1));
    return 0;
}
