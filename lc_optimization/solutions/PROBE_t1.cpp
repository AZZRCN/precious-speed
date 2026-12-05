// Thread/core probe (NT threads). Fixed CPU work; WA output; only TIME matters.
#include <cstdio>
#include <cstdint>
#include <thread>
#include <vector>
static constexpr uint64_t WORK = 400000000ULL;
static uint64_t spin(uint64_t n) {
    uint64_t x = 0x9E3779B97F4A7C15ULL;
    for (uint64_t i = 0; i < n; ++i) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; }
    return x;
}
int main() {
    const int nt = 1;
    std::vector<std::thread> th;
    uint64_t acc = 0;
    for (int i = 0; i < nt; ++i) th.emplace_back([&acc]{ acc += spin(WORK); });
    for (auto& t : th) t.join();
    std::printf("%llu\n", (unsigned long long)(acc & 1u));
    return 0;
}
