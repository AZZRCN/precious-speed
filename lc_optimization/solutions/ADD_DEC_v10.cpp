// ADD_DEC: Library Checker addition_of_big_integers (decimal)
// Standalone rewrite: no big-integer library.
//   fast path (<=18 digits): u64 + SIMD madd chains
//   long path  (>18 digits): base-10000 limbs (uint32) with carry/borrow chains
#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <immintrin.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>

namespace hint {
struct OutTable {
    uint32_t t[10000];
    constexpr OutTable() : t() {
        for (int i = 0; i < 10000; i++)
            t[i] = uint32_t(i / 1000 + '0') | (uint32_t(i / 100 % 10 + '0') << 8) |
                   (uint32_t(i / 10 % 10 + '0') << 16) | (uint32_t(i % 10 + '0') << 24);
    }
};
constexpr OutTable outTable{};
}

#include <cstdio>
#include <cstring>
#ifdef __linux__
#include <sys/stat.h>
#include <sys/mman.h>
#include <unistd.h>
#endif
namespace {
#if defined(HINT_OP_DIV)
    static constexpr size_t OBUF_SIZE = 32 << 20;  // 32MB (DIV T≤2×10⁶ 无总字符数限制)
#else
    static constexpr size_t OBUF_SIZE = 8 << 20;   // 8MB (ADD/MUL 总输出 ≤4MB)
#endif
    // oBuffer: prefer mmap + MADV_HUGEPAGE (set in initInput) to reduce TLB miss;
    // fallback to static array if mmap unavailable. Verified 5-6% gain in fast_io bench.
    static char oBufferFallback[OBUF_SIZE];
    static char* oBuffer = oBufferFallback;
    static char* oCursor = oBufferFallback;

    void flushOutput() {
        // 直接 write() syscall, 绕过 fwrite 的 libc 内部缓冲 (默认可能仅 4KB/8KB),
        // 避免大输出时多次 write() 调用
#ifdef __linux__
        ssize_t total = oCursor - (oBuffer + 32);
        const char* ptr = oBuffer + 32;
        while (total > 0) {
            ssize_t n = write(STDOUT_FILENO, ptr, total);
            if (n <= 0) break;
            ptr += n;
            total -= n;
        }
#else
        std::fwrite(oBuffer, 1, oCursor - oBuffer, stdout);
#endif
    }

    // === 快速输入 (mmap 零拷贝 Linux / fread 一次性 Windows fallback) ===
    // 对齐 best/add.cpp 策略: SWAR 64-bit 批量找分隔符, 绕过 cin 流提取
    static constexpr size_t IBUF_SIZE = 8 << 20;  // 8MB (LC 总输入 ≤ 4MB)
    static char* iBuffer = nullptr;  // 堆分配 + 大页, 降低 TLB miss
    static const char *iCursor = iBuffer, *iEnd = iBuffer;

    static void initInput() {
        // FTZ + DAZ: 防止 FFT 蝶形产生 denormal 浮点数 (x86 处理 denormal 慢 20-50x)
        // FTZ (Flush-To-Zero): 输出 denormal → 0; DAZ (Denormals-Are-Zero): 输入 denormal → 0
        // 安全性: FFT 输入 uint16→double (0~9999), twiddle cos/sin ([-1,1]) 均非 denormal;
        //         denormal 只在蝶形相近值相减时出现, 此时值已极小, 对结果贡献可忽略 (FFTW 默认启用)
        _MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);
        _MM_SET_DENORMALS_ZERO_MODE(_MM_DENORMALS_ZERO_ON);
#ifdef __linux__
        // Upgrade output buffer to mmap + MADV_HUGEPAGE (reduces TLB miss for large
        // output buffers; 32MB DIV case benefits most). Only upgrade once.
        if (oBuffer == oBufferFallback) {
            void *m = mmap(nullptr, OBUF_SIZE, PROT_READ | PROT_WRITE,
                           MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (m != MAP_FAILED) {
                madvise(m, OBUF_SIZE, MADV_HUGEPAGE);
                oBuffer = static_cast<char *>(m);
                oCursor = oBuffer;
            }
        }
        // === Input mmap (zero-copy + one anonymous page before/after) ===
        struct stat status;
        if (fstat(STDIN_FILENO, &status) == 0 && status.st_size > 0) {
            size_t n = size_t(status.st_size);
            long pg = sysconf(_SC_PAGESIZE);
            char *res = (char *)mmap(nullptr, n + 2 * size_t(pg), PROT_READ | PROT_WRITE,
                                     MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (res != MAP_FAILED) {
                void *fm = mmap(res + pg, n, PROT_READ,
                                MAP_PRIVATE | MAP_FIXED | MAP_POPULATE, STDIN_FILENO, 0);
                if (fm != MAP_FAILED) {
                    std::memcpy(res + pg - 128, res + pg, 128);
                    iCursor = res + pg;
                    iEnd = res + pg + n;
                    return;
                }
                munmap(res, n + 2 * size_t(pg));
            }
        }
#endif
        if (iBuffer == nullptr) {
            void *m = mmap(nullptr, IBUF_SIZE + 8192, PROT_READ | PROT_WRITE,
                           MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (m != MAP_FAILED) {
                iBuffer = static_cast<char *>(m) + 64;
            } else {
                static char fb[IBUF_SIZE + 8192];
                iBuffer = fb + 64;
            }
        }
        size_t n = std::fread(iBuffer, 1, IBUF_SIZE - 1, stdin);
        iBuffer[n] = '\n';  // 哨兵, 确保 SWAR 能终止
        iCursor = iBuffer;
        iEnd = iBuffer + n;
    }

    // SWAR 64-bit: 找从 p 起第一个 < 0x21 的字节 (空白/换行/制表), 返回 token 长度
    // 对齐 best/add.cpp readFromCursor 的位运算技巧
    // 边界安全: SWAR 仅在剩余 >=8 字节时运行; 末尾 0-7 字节走标量回退,
    //           避免 mmap 末页 (文件大小恰为页整数倍且无尾换行) 越界读
    // 从 iCursor 解析一个 Integer (支持负号), 推进 iCursor 到下一个 token
    // Unchecked variant: skips digit validation (caller guarantees digits)
    // Used when readToken already verified token boundaries on well-formed input
    // SWAR parse 8 ASCII digits from uint64 value (no memcpy needed)
    // Daniel Lemire technique: 3 multiplies to combine 8 digit nibbles
    // Combined parse + boundary detection: parse positive integer from s,
    // stop at first non-digit byte, set len to token length.
    // V7: 8-byte umask check + ctz length + shift-align SWAR (rogeryoungh technique)
    // umask = u & (u + 0x06..06) & 0xF0..F0; if == 0x30..30 then all 8 bytes digits
    // else dl = ctz(umask ^ 0x30..30) >> 3 = digit count; shift align + SWAR parse
    // Verified -9.8% vs V4 merged in fast_io.cpp bench (7.595 vs 8.416ms).
    // ---------------------------------------------------------------- OPT-A4
    // 无分支 SIMD 解析。动机(callgrind 实测): 旧 parsePositiveUntilNondigit 按
    // "是否 >=8 位 / 是否 >=16 位" 分层, 而 small_00 的位数在 1..18 均匀分布,
    // P(>=8)=11/18=61% —— 正好是分支预测器最坏的情形。该函数独占了 A2 版全部
    // 分支误预测的 61.4% (336,067 / 547,800)。
    // 改造: 一次看 32 字节 -> movemask+ctz 直接得 token 长度 -> pshufb 右对齐
    // -> 定长 madd 链求值。主分支变成 P(<=16 位)=16/18=89% 的强偏斜分支。
    alignas(16) static const int8_t kShufRight[17][16] = {
        {-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128},
        {-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,   0},
        {-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,   0,   1},
        {-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,   0,   1,   2},
        {-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,   0,   1,   2,   3},
        {-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,   0,   1,   2,   3,   4},
        {-128,-128,-128,-128,-128,-128,-128,-128,-128,-128,   0,   1,   2,   3,   4,   5},
        {-128,-128,-128,-128,-128,-128,-128,-128,-128,   0,   1,   2,   3,   4,   5,   6},
        {-128,-128,-128,-128,-128,-128,-128,-128,   0,   1,   2,   3,   4,   5,   6,   7},
        {-128,-128,-128,-128,-128,-128,-128,   0,   1,   2,   3,   4,   5,   6,   7,   8},
        {-128,-128,-128,-128,-128,-128,   0,   1,   2,   3,   4,   5,   6,   7,   8,   9},
        {-128,-128,-128,-128,-128,   0,   1,   2,   3,   4,   5,   6,   7,   8,   9,  10},
        {-128,-128,-128,-128,   0,   1,   2,   3,   4,   5,   6,   7,   8,   9,  10,  11},
        {-128,-128,-128,   0,   1,   2,   3,   4,   5,   6,   7,   8,   9,  10,  11,  12},
        {-128,-128,   0,   1,   2,   3,   4,   5,   6,   7,   8,   9,  10,  11,  12,  13},
        {-128,   0,   1,   2,   3,   4,   5,   6,   7,   8,   9,  10,  11,  12,  13,  14},
        {   0,   1,   2,   3,   4,   5,   6,   7,   8,   9,  10,  11,  12,  13,  14,  15}
    };

    // 每字节是否 '0'..'9' 的位掩码
    static inline uint32_t digitMask16(__m128i v) {
        __m128i sub = _mm_sub_epi8(v, _mm_set1_epi8('0'));
        __m128i le9 = _mm_cmpeq_epi8(_mm_min_epu8(sub, _mm_set1_epi8(9)), sub);
        return uint32_t(_mm_movemask_epi8(le9));
    }

    // 解析 v 的前 dl (<=16) 位十进制, 全程无分支
    // maddubs: [d0,d1] -> d0*10+d1 ; madd: [x,y] -> x*100+y ; 再 *10000+
    static inline uint64_t simdParse16(__m128i v, uint32_t dl) {
        __m128i d = _mm_sub_epi8(v, _mm_set1_epi8('0'));
        __m128i a = _mm_shuffle_epi8(
            d, _mm_load_si128(reinterpret_cast<const __m128i *>(kShufRight[dl])));
        __m128i t1 = _mm_maddubs_epi16(a, _mm_set1_epi16(0x010A));      // 10,1
        __m128i t2 = _mm_madd_epi16(t1, _mm_set1_epi32(0x00010064));    // 100,1
        __m128i t3 = _mm_packus_epi32(t2, t2);
        __m128i t4 = _mm_madd_epi16(t3, _mm_set1_epi32(0x00012710));    // 10000,1
        uint64_t hi = uint32_t(_mm_cvtsi128_si32(t4));
        uint64_t lo = uint32_t(_mm_extract_epi32(t4, 1));
        return hi * 100000000ULL + lo;
    }

    // int64 to string, write to oBuffer (no Integer overhead)
    // OPT: 10000-base decomposition + outTable lookup, division count 18->5
    // ---------------------------------------------------------------- OPT-A2
    // decDigits: 十进制位数, 无分支 (Lemire). x >= 1 required.
    static inline uint32_t decDigits(uint64_t x) {
        static const uint64_t kPow10[20] = {
            1ULL, 10ULL, 100ULL, 1000ULL, 10000ULL,
            100000ULL, 1000000ULL, 10000000ULL, 100000000ULL, 1000000000ULL,
            10000000000ULL, 100000000000ULL, 1000000000000ULL,
            10000000000000ULL, 100000000000000ULL, 1000000000000000ULL,
            10000000000000000ULL, 100000000000000000ULL,
            1000000000000000000ULL, 10000000000000000000ULL};
        uint32_t lz = 63u - uint32_t(__builtin_clzll(x));   // 0..63
        uint32_t d = ((lz + 1u) * 1233u) >> 12;             // floor(log10) guess
        return d + uint32_t(x >= kPow10[d]) ;               // 1..20, branchless
    }

    // writeI64NL: 把 '-' + 十进制数字 + '\n' 一次性写出, 零数据相关分支。
    // small_00 的位数在 1..18 均匀分布 -> 旧版 while(uv>=10000) 的迭代次数
    // 0..4 完全随机, 分支预测器必然失效(每次 misprediction ~17 cycle)。
    // 这里改为: 定长展开成 5 组 4 位(含前导零)写入栈上 scratch, 再按位数偏移
    // 做一次 32 字节非对齐搬运。用固定吞吐换掉不可预测分支。
    // 从 iCursor 读 token (不解析), 推进游标, 返回 token 起始指针和长度

    // ================= ADD_HEX-v31 style decimal fast path =================
    template <int N, uint8_t X> struct AdFill16 {
        alignas(16) uint8_t b[16];
        constexpr AdFill16() : b{} { for (int i = 0; i < 16; ++i) b[i] = X; }
    };
    template <int N, uint8_t X> struct AdFill32 {
        alignas(32) uint8_t b[32];
        constexpr AdFill32() : b{} { for (int i = 0; i < 32; ++i) b[i] = X; }
    };
    alignas(16) static constexpr AdFill16<0, uint8_t('0')> AD_K0{};
    alignas(16) static constexpr uint8_t AD_K0A[16] = {
        0x0A, 0x01, 0x0A, 0x01, 0x0A, 0x01, 0x0A, 0x01,
        0x0A, 0x01, 0x0A, 0x01, 0x0A, 0x01, 0x0A, 0x01};   // 10,1 (epi16)
    alignas(16) static constexpr uint8_t AD_K100[16] = {
        0x64, 0x00, 0x01, 0x00, 0x64, 0x00, 0x01, 0x00,
        0x64, 0x00, 0x01, 0x00, 0x64, 0x00, 0x01, 0x00};   // 100,1 (epi32)
    alignas(16) static constexpr uint8_t AD_K1E4[16] = {
        0x10, 0x27, 0x01, 0x00, 0x10, 0x27, 0x01, 0x00,
        0x10, 0x27, 0x01, 0x00, 0x10, 0x27, 0x01, 0x00};   // 10000,1 (epi32)
    alignas(32) static constexpr AdFill32<0, uint8_t('\n')> AD_KNL{};
    alignas(32) static constexpr AdFill32<0, uint8_t(' ')> AD_KSP{};
    // mask keeping the LAST L bytes of a 16B window (end-anchored token load)
    struct AdEndMask {
        alignas(16) uint8_t m[17][16];
        constexpr AdEndMask() : m{} {
            for (int L = 0; L <= 16; ++L)
                for (int i = 0; i < 16; ++i) m[L][i] = (i >= 16 - L) ? 0xFF : 0x00;
        }
    };
    alignas(16) static constexpr AdEndMask AD_ENDMASK{};

    static inline __m128i AdM128(const void *p) {
        __m128i v;
        __asm__("vmovdqa %1, %0" : "=x"(v) : "m"(*(const __m128i *)p));
        return v;
    }
    static inline __m256i AdM256(const void *p) {
        __m256i v;
        __asm__("vmovdqa %1, %0" : "=x"(v) : "m"(*(const __m256i *)p));
        return v;
    }

    alignas(32) static constexpr uint8_t AD_K0_256[32] = {
        '0','0','0','0','0','0','0','0','0','0','0','0','0','0','0','0',
        '0','0','0','0','0','0','0','0','0','0','0','0','0','0','0','0'};
    alignas(32) static constexpr uint8_t AD_K0A_256[32] = {
        0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,
        0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01,0x0A,0x01};
    alignas(32) static constexpr uint8_t AD_K100_256[32] = {
        0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,
        0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00,0x64,0x00,0x01,0x00};
    alignas(32) static constexpr uint8_t AD_K1E4_256[32] = {
        0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,
        0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00,0x10,0x27,0x01,0x00};
    alignas(32) static constexpr uint8_t AD_KNEG[32] = {
        '-','-','-','-','-','-','-','-','-','-','-','-','-','-','-','-',
        '-','-','-','-','-','-','-','-','-','-','-','-','-','-','-','-'};

    // both tokens at once: lane0 = A, lane1 = B (each <=16 digits)
    __attribute__((always_inline)) static inline void decParse2(const char *ea, int la, const char *eb, int lb,
                                 uint64_t &pa, uint64_t &pb) {
        __m128i wA = _mm_loadu_si128((const __m128i *)(ea - 16));
        __m128i wB = _mm_loadu_si128((const __m128i *)(eb - 16));
        __m256i W = _mm256_set_m128i(wB, wA);
        __m256i M = _mm256_set_m128i(
            _mm_load_si128((const __m128i *)AD_ENDMASK.m[lb]),
            _mm_load_si128((const __m128i *)AD_ENDMASK.m[la]));
        __m256i d = _mm256_sub_epi8(W, _mm256_load_si256((const __m256i *)AD_K0_256));
        d = _mm256_and_si256(d, M);
        __m256i t1 = _mm256_maddubs_epi16(d, _mm256_load_si256((const __m256i *)AD_K0A_256));
        __m256i t2 = _mm256_madd_epi16(t1, _mm256_load_si256((const __m256i *)AD_K100_256));
        __m256i t3 = _mm256_packus_epi32(t2, t2);
        __m256i t4 = _mm256_madd_epi16(t3, _mm256_load_si256((const __m256i *)AD_K1E4_256));
        __m128i lo = _mm256_castsi256_si128(t4);
        __m128i hi = _mm256_extracti128_si256(t4, 1);
        pa = uint64_t(uint32_t(_mm_cvtsi128_si32(lo))) * 100000000ULL +
             uint64_t(uint32_t(_mm_extract_epi32(lo, 1)));
        pb = uint64_t(uint32_t(_mm_cvtsi128_si32(hi))) * 100000000ULL +
             uint64_t(uint32_t(_mm_extract_epi32(hi, 1)));
    }

    // last <=16 decimal digits ending at `end` -> u64
    static inline uint64_t decParse16(const char *end, int len) {
        __m128i v = _mm_loadu_si128((const __m128i *)(end - 16));
        __m128i d = _mm_sub_epi8(v, AdM128(AD_K0.b));
        d = _mm_and_si128(d, _mm_load_si128((const __m128i *)AD_ENDMASK.m[len]));
        __m128i t1 = _mm_maddubs_epi16(d, AdM128(AD_K0A));
        __m128i t2 = _mm_madd_epi16(t1, AdM128(AD_K100));
        __m128i t3 = _mm_packus_epi32(t2, t2);
        __m128i t4 = _mm_madd_epi16(t3, AdM128(AD_K1E4));
        return uint64_t(uint32_t(_mm_cvtsi128_si32(t4))) * 100000000ULL +
               uint64_t(uint32_t(_mm_extract_epi32(t4, 1)));
    }
    // 17..18 digits ending at `end`
    static inline uint64_t decParse18(const char *end, int len) {
        uint64_t lo = decParse16(end, 16);
        uint64_t hv = uint64_t((uint8_t)end[-17]) - '0';
        if (len == 18) hv = (uint64_t((uint8_t)end[-18]) - '0') * 10 + hv;
        return hv * 10000000000000000ULL + lo;
    }

    // '-' + decimal + '\n' straight into the output cursor; the five 4-byte
    // groups are stored at their final addresses (leading zeros land before
    // oCursor), so there is no stack scratch / 32B store-forwarding round trip.
    // write the 20-byte image at `op`; uv/neg/d already known.  returns bytes written.
    __attribute__((always_inline)) static inline uint32_t fmtAt(uint64_t uv, uint32_t neg, uint32_t d, char *op) {

        // four independent fixed-point divisions (all from uv, no serial remainder chain)
        const uint64_t a = uv / 10000ULL;                    // uv / 1e4
        const uint64_t b = uv / 100000000ULL;                // uv / 1e8
        const uint64_t c = uv / 1000000000000ULL;            // uv / 1e12
        const uint64_t e = uv / 10000000000000000ULL;        // uv / 1e16
        uint32_t g0 = uint32_t(uv - a * 10000ULL);
        uint32_t g1 = uint32_t(a - b * 10000ULL);
        uint32_t g2 = uint32_t(b - c * 10000ULL);
        uint32_t g3 = uint32_t(c - e * 10000ULL);
        uint32_t q2 = uint32_t(e);                           // 0..199

        alignas(32) char sc[64];
        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);
        std::memcpy(sc + 4,  &hint::outTable.t[g3], 4);
        std::memcpy(sc + 8,  &hint::outTable.t[g2], 4);
        std::memcpy(sc + 12, &hint::outTable.t[g1], 4);
        std::memcpy(sc + 16, &hint::outTable.t[g0], 4);
        sc[20] = '\n';
        sc[19 - d] = '-';
        std::memcpy(op, sc + 20 - d - neg, 32);
        return d + neg + 1;
    }

    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {
        uint32_t neg = uint32_t(val < 0);
        uint64_t m = uint64_t(-int64_t(neg));
        uint64_t uv = (uint64_t(val) ^ m) - m;
        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        op += fmtAt(uv, neg, d, op);
    }

    // one case: signs from the pre-computed '-' mask, merged parse, format
    static char *emitLong(const char *p, int isp, int inl, char *op);

    __attribute__((always_inline)) static inline int64_t adValFast(
        const char *p, int isp, int inl, uint32_t mneg, int &isLong) {
        int nega = int(mneg & 1u);
        int negb = int((mneg >> (isp + 1)) & 1u);
        int diga = isp - nega;
        int digb = inl - isp - 1 - negb;
        if (__builtin_expect((unsigned(diga) - 1 < 18) & (unsigned(digb) - 1 < 18), 1)) {
            uint64_t pa, pb;
            uint32_t la16 = (diga > 16) ? 16u : uint32_t(diga);
            uint32_t lb16 = (digb > 16) ? 16u : uint32_t(digb);
            decParse2(p + isp, int(la16), p + inl, int(lb16), pa, pb);
            {
                uint32_t sA = *(const uint16_t *)(p + nega);
                uint32_t sB = *(const uint16_t *)(p + isp + 1 + negb);
                uint64_t a0 = uint64_t((sA & 0xFFu) - '0'), a1 = uint64_t(((sA >> 8) & 0xFFu) - '0');
                uint64_t b0 = uint64_t((sB & 0xFFu) - '0'), b1 = uint64_t(((sB >> 8) & 0xFFu) - '0');
                uint64_t hA = (diga == 18) ? (a0 * 10 + a1) : a0;
                uint64_t hB = (digb == 18) ? (b0 * 10 + b1) : b0;
                hA &= uint64_t(-int64_t(diga > 16));
                hB &= uint64_t(-int64_t(digb > 16));
                pa += hA * 10000000000000000ULL;
                pb += hB * 10000000000000000ULL;
            }
            uint64_t ma = uint64_t(-int64_t(nega)), mb = uint64_t(-int64_t(negb));
            int64_t va = int64_t((pa ^ ma) - ma);
            int64_t vb = int64_t((pb ^ mb) - mb);
            isLong = 0;
            return va + vb;
        }
        isLong = 1;
        return 0;
    }

    __attribute__((always_inline)) static inline char *adEmitOne(
        const char *p, int isp, int inl, uint32_t mneg, char *op) {
        int isLong;
        int64_t v = adValFast(p, isp, inl, mneg, isLong);
        if (__builtin_expect(!isLong, 1)) {
            writeI64Fast(v, op);
            return op;
        }
        return emitLong(p, isp, inl, op);
    }


    // ================= long path: base-1e4 limbs (v6) =================
    static constexpr int MAXL = 500016;
    static uint32_t *LA = nullptr, *LB = nullptr, *LR = nullptr;

    static void initLongBufs() {
        size_t lsz = size_t(MAXL + 4) * 4 * 3;
        void *l = mmap(nullptr, lsz, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (l == MAP_FAILED) {
            static uint32_t fb[(MAXL + 4) * 3];
            l = fb;
        } else {
            madvise(l, lsz, MADV_HUGEPAGE);
        }
        LA = (uint32_t *)l;
        LB = LA + (MAXL + 4);
        LR = LB + (MAXL + 4);
    }

    static int parseLimbs(const char *s, int len, uint32_t *out) {
        const char *end = s + len;
        int n = 0;
        __m128i k0 = _mm_set1_epi8('0');
        __m128i k01 = _mm_set1_epi16(0x010A);
        __m128i k100 = _mm_set1_epi32(0x00010064);
        while (end - s >= 16) {
            end -= 16;
            __m128i d = _mm_sub_epi8(_mm_loadu_si128((const __m128i *)end), k0);
            __m128i t1 = _mm_maddubs_epi16(d, k01);
            __m128i t2 = _mm_madd_epi16(t1, k100);
            t2 = _mm_shuffle_epi32(t2, _MM_SHUFFLE(0, 1, 2, 3));
            _mm_storeu_si128((__m128i *)(out + n), t2);
            n += 4;
        }
        int rem = int(end - s);
        if (rem > 0) {
            int first = rem & 3;
            if (first == 0) first = 4;
            for (int k = rem - 4; k >= first; k -= 4) {
                uint32_t v = 0;
                for (int j = 0; j < 4; j++) v = v * 10 + uint32_t(s[k + j] - '0');
                out[n++] = v;
            }
            uint32_t v = 0;
            for (int j = 0; j < first; j++) v = v * 10 + uint32_t(s[j] - '0');
            out[n++] = v;
        }
        while (n > 1 && out[n - 1] == 0) --n;
        return n;
    }

    static int cmpLimbs(const uint32_t *a, int na, const uint32_t *b, int nb) {
        if (na != nb) return na > nb ? 1 : -1;
        for (int i = na - 1; i >= 0; --i)
            if (a[i] != b[i]) return a[i] > b[i] ? 1 : -1;
        return 0;
    }

    static int addLimbs(const uint32_t *a, int na, const uint32_t *b, int nb, uint32_t *r) {
        int mn = na < nb ? na : nb, mx = na > nb ? na : nb;
        const uint32_t *L = (na >= nb) ? a : b;
        uint32_t c = 0;
        int i = 0;
        for (; i < mn; ++i) {
            uint32_t s = a[i] + b[i] + c;
            uint32_t cy = s >= 10000u;
            r[i] = s - cy * 10000u;
            c = cy;
        }
        for (; i < mx; ++i) {
            uint32_t s = L[i] + c;
            uint32_t cy = s >= 10000u;
            r[i] = s - cy * 10000u;
            c = cy;
        }
        if (c) r[mx++] = 1;
        return mx;
    }

    static int subLimbs(const uint32_t *a, int na, const uint32_t *b, int nb, uint32_t *r) {
        uint32_t br = 0;
        int i = 0;
        for (; i < nb; ++i) {
            uint32_t bi = b[i] + br;
            uint32_t ai = a[i];
            br = ai < bi;
            r[i] = ai - bi + br * 10000u;
        }
        for (; i < na; ++i) {
            uint32_t ai = a[i];
            uint32_t d1 = ai - br;
            uint32_t nb2 = ai < br;
            r[i] = d1 + nb2 * 10000u;
            br = nb2;
        }
        int n = na;
        while (n > 1 && r[n - 1] == 0) --n;
        return n;
    }

    static char *formatLimbs(const uint32_t *r, int n, int sign, char *op) {
        if (sign && !(n == 1 && r[0] == 0)) *op++ = '-';
        uint32_t top = r[n - 1];
        char buf[4];
        std::memcpy(buf, &hint::outTable.t[top], 4);
        int skip = 0;
        while (skip < 3 && buf[skip] == '0') ++skip;
        std::memcpy(op, buf + skip, size_t(4 - skip));
        op += 4 - skip;
        for (int i = n - 2; i >= 0; --i) {
            std::memcpy(op, &hint::outTable.t[r[i]], 4);
            op += 4;
        }
        *op++ = '\n';
        return op;
    }

    // SIMD scan for the next byte <= ' '
    static inline const char *scanSpace(const char *q, __m256i vsp) {
        for (;;) {
            __m256i vv = _mm256_loadu_si256((const __m256i *)q);
            uint32_t m = uint32_t(_mm256_movemask_epi8(
                _mm256_cmpeq_epi8(_mm256_max_epu8(vv, vsp), vsp)));
            if (m) return q + _tzcnt_u32(m);
            q += 32;
        }
    }

    // long / >18-digit line: original token scanning + Integer path
    static char *emitLong(const char *p, int isp, int inl, char *op) {
        int nega = (p[0] == '-');
        int negb = (p[isp + 1] == '-');
        const char *as = p + nega;
        int la = isp - nega;
        const char *bs = p + isp + 1 + negb;
        int lb = inl - isp - 1 - negb;
        int na = parseLimbs(as, la, LA);
        int nb = parseLimbs(bs, lb, LB);
        int nr, sign;
        if (nega == negb) {
            nr = addLimbs(LA, na, LB, nb, LR);
            sign = nega;
        } else {
            int c = cmpLimbs(LA, na, LB, nb);
            if (c == 0) {
                *op++ = '0';
                *op++ = '\n';
                return op;
            }
            if (c > 0) { nr = subLimbs(LA, na, LB, nb, LR); sign = nega; }
            else { nr = subLimbs(LB, nb, LA, na, LR); sign = negb; }
        }
        return formatLimbs(LR, nr, sign, op);
    }

    // line longer than 64B: scan the two tokens, then the limb path
    static void adSlowLine() {
        const __m256i vsp = _mm256_set1_epi8(' ');
        const char *p = iCursor;
        const char *q = scanSpace(p, vsp);
        int isp = int(q - p);
        ++q;
        const char *e = scanSpace(q, vsp);
        int inl = int(e - p);
        oCursor = emitLong(p, isp, inl, oCursor);
        iCursor = p + inl + 1;
    }

}

int main() {
    initLongBufs();
    initInput();
    size_t t = 0;
    while (iCursor < iEnd && *iCursor >= '0' && *iCursor <= '9') {
        t = t * 10 + size_t(*iCursor++ - '0');
    }
    if (iCursor < iEnd && *iCursor < 0x21) iCursor++;
    oCursor += 32;

    const __m256i VNL = AdM256(AD_KNL.b);
    const __m256i VSP = AdM256(AD_KSP.b);
    const __m256i VNEG = AdM256(AD_KNEG);

    const char *p = iCursor;
    char *op = oCursor;
    while (t) {
        __builtin_prefetch(p + 1024, 0, 0);
        __m256i v0 = _mm256_loadu_si256((const __m256i *)p);
        __m256i v1 = _mm256_loadu_si256((const __m256i *)(p + 32));
        uint32_t n0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL)));
        uint32_t n1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNL)));
        uint32_t s0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VSP)));
        uint32_t s1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VSP)));
        uint32_t g0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNEG)));
        uint32_t g1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNEG)));
        uint64_t nm = uint64_t(n0) | (uint64_t(n1) << 32);
        uint64_t sp = uint64_t(s0) | (uint64_t(s1) << 32);
        uint64_t mn = uint64_t(g0) | (uint64_t(g1) << 32);

        if (__builtin_expect(n0 != 0, 1) && t >= 2) {
            int inl1 = int(_tzcnt_u32(n0));
            uint64_t rest = nm & (~0ULL << (inl1 + 1));      // inl1 < 32 here
            if (rest != 0) {
                int inl2 = int(_tzcnt_u64(rest));
                uint64_t lowmask = (1ULL << (inl1 + 1)) - 1;
                int isp1 = int(_tzcnt_u64(sp & lowmask));
                int isp2 = int(_tzcnt_u64(sp & ~lowmask));
                if (isp1 < inl1 && isp2 < inl2) {
                    int L1, L2;
                    int64_t v1 = adValFast(p, isp1, inl1, uint32_t(mn), L1);
                    int64_t v2 = adValFast(p + inl1 + 1, isp2 - inl1 - 1, inl2 - inl1 - 1,
                                           uint32_t(mn >> (inl1 + 1)), L2);
                    if (__builtin_expect(!L1 & !L2, 1)) {
                        // both digit counts are known before any store -> store addresses
                        // no longer sit at the end of the format dependency chain
                        uint32_t n1 = uint32_t(v1 < 0), n2 = uint32_t(v2 < 0);
                        uint64_t m1 = uint64_t(-int64_t(n1)), m2 = uint64_t(-int64_t(n2));
                        uint64_t uv1 = (uint64_t(v1) ^ m1) - m1;
                        uint64_t uv2 = (uint64_t(v2) ^ m2) - m2;
                        uint32_t d1 = (uv1 == 0) ? 1u : decDigits(uv1);
                        uint32_t d2 = (uv2 == 0) ? 1u : decDigits(uv2);
                        uint32_t l1 = d1 + n1 + 1;
                        fmtAt(uv1, n1, d1, op);
                        fmtAt(uv2, n2, d2, op + l1);
                        op += l1 + d2 + n2 + 1;
                    } else {
                        op = adEmitOne(p, isp1, inl1, uint32_t(mn), op);
                        op = adEmitOne(p + inl1 + 1, isp2 - inl1 - 1, inl2 - inl1 - 1,
                                       uint32_t(mn >> (inl1 + 1)), op);
                    }
                    p += inl2 + 1;
                    t -= 2;
                    continue;
                }
            }
        }

        // single case (odd tail, >32B line, or no space found in the 64B window)
        int inl, isp;
        if (__builtin_expect(n0 != 0, 1)) {
            inl = int(_tzcnt_u32(n0));
            isp = s0 ? int(_tzcnt_u32(s0)) : -1;
        } else {
            if (__builtin_expect(n1 == 0, 0)) {
                iCursor = p;
                oCursor = op;
                adSlowLine();
                p = iCursor;
                op = oCursor;
                t -= 1;
                continue;
            }
            inl = 32 + int(_tzcnt_u32(n1));
            isp = s0 ? int(_tzcnt_u32(s0)) : 32 + int(_tzcnt_u32(s1));
        }
        if (__builtin_expect(isp < 0, 0)) {
            iCursor = p;
            oCursor = op;
            adSlowLine();
            p = iCursor;
            op = oCursor;
            t -= 1;
            continue;
        }
        op = adEmitOne(p, isp, inl, uint32_t(mn), op);
        p += inl + 1;
        t -= 1;
    }
    oCursor = op;
    flushOutput();
    return 0;
}
