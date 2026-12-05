"""候选2: split_b2 的 k=14 digit 提取向量化 (vpsrlvq + permutevar + cvtepi32_pd)。
   现状: 每 4 digit 约 21 条指令(逐 digit 移位/掩码/cvt/store); 新版约 9 条。"""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import connect, run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
base = open(r"E:\lc_boost\deliver\MUL_HEX_v6.cpp", encoding="utf-8").read()

old = """    if (k == 14) {
        const size_t vend4 = (total > 4) ? total - 4 : 0;
        for (; j < vend4; j += 4) {
            const size_t b = j * 14, li = b >> 6;
            const u32 sh = (u32)(b & 63);
            const u64 w0 = src[li], w1 = (li + 1 < n) ? src[li + 1] : 0;
            const u64 lo = (u64)((((u128)w1 << 64) | w0) >> sh);
            g[j + 0] = (double)(u32)(lo & m);
            g[j + 1] = (double)(u32)((lo >> 14) & m);
            g[j + 2] = (double)(u32)((lo >> 28) & m);
            g[j + 3] = (double)(u32)((lo >> 42) & m);
        }
    } else {"""
assert old in base
new = """    if (k == 14) {
        // 向量化: 4 个 digit 落在 56 bit 内 -> 一次 vpsrlvq 取 4 个移位副本, 掩码后
        // 用 permutevar8x32 把 4 个低 32 位打包, 再一次 cvtepi32_pd 转 4 个 double。
        const size_t vend4 = (total > 4) ? total - 4 : 0;
        if (vend4 >= 4) {
            const __m256i SH = _mm256_set_epi64x(42, 28, 14, 0);
            const __m256i MSK = _mm256_set1_epi64x(0x3FFF);
            const __m256i IDX = _mm256_setr_epi32(0, 2, 4, 6, 0, 0, 0, 0);
            for (; j + 4 <= vend4; j += 4) {
                const size_t b = j * 14, li = b >> 6;
                const u32 sh = (u32)(b & 63);
                const u64 w0 = src[li], w1 = (li + 1 < n) ? src[li + 1] : 0;
                const u64 lo = (u64)((((u128)w1 << 64) | w0) >> sh);
                __m256i v = _mm256_set1_epi64x((long long)lo);
                v = _mm256_and_si256(_mm256_srlv_epi64(v, SH), MSK);
                __m256i pk = _mm256_permutevar8x32_epi32(v, IDX);
                _mm256_storeu_pd(g + j, _mm256_cvtepi32_pd(_mm256_castsi256_si128(pk)));
            }
        }
    } else {"""
src = base.replace(old, new, 1)
open(r"E:\lc_boost\work\v6b.cpp", "w", encoding="utf-8").write(src)
print("wrote v6b.cpp")

mh.build(c, r"E:\lc_boost\work\v6b.cpp", "v6b")
mh.check(c, "v6b")
for case in ["fft_killer_00", "max_max_00", "large_small_00", "small_00"]:
    a = mh.measure(c, "deliver_v6", case, 3).get("cycles", 0)
    b = mh.measure(c, "v6b", case, 3).get("cycles", 0)
    print(f"{case:16s} v6={a/1e6:7.2f}M  v6b={b/1e6:7.2f}M  {((b-a)/a*100 if a else 0):+6.2f}%")
c.close()
