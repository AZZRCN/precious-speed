import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
SRC = r"E:\precious_speed\BEST_20260913\MUL.CPP"     # 从 v1 原件出发（不基于 v2！）
s = open(SRC, encoding="utf-8", errors="replace").read()

ADD = r'''
    // 256-bit 复数乘 (re/im interleaved, 2 个复数) —— 用于 twiddle 表构建
    static inline __m256d complexMultiply256(__m256d a, __m256d b) {
        return _mm256_fmaddsub_pd(_mm256_unpacklo_pd(a, a), b,
                                  _mm256_mul_pd(_mm256_unpackhi_pd(a, a), _mm256_permute_pd(b, 1)));
    }
'''
anchor = "        void resize(std::uint32_t transformLength) {"
assert anchor in s
s = s.replace(anchor, ADD + anchor, 1)

OLD = """                for (std::uint32_t i = length; i != transformLength >> 1; ++i)
                    twiddleFactors[i] = complexMultiply(baseFactors[i & (halfSize - 1)], baseFactors[halfSize | (i >> halfLog)]);"""
assert OLD in s
NEW = """                // 分块 + 2 复数/迭代: 固定 hi 索引时 lo 段连续, 省掉逐元素的位运算,
                // 并用 256-bit 复乘一次算 2 个 twiddle (数值与原式完全等价)。
                {
                    const std::uint32_t n2 = transformLength >> 1, msk = halfSize - 1;
                    std::uint32_t i = length;
                    while (i < n2) {
                        const std::uint32_t h = i >> halfLog;
                        const std::uint32_t base0 = h << halfLog;
                        const std::uint32_t lEnd = ((n2 - base0) < halfSize) ? (n2 - base0) : halfSize;
                        const __m128d hi1 = baseFactors[halfSize | h];
                        const __m256d vhi = _mm256_set_m128d(hi1, hi1);
                        std::uint32_t l = i - base0;
                        for (; l + 2 <= lEnd; l += 2)
                            _mm256_storeu_pd(reinterpret_cast<double *>(twiddleFactors + base0 + l),
                                             complexMultiply256(
                                                 _mm256_loadu_pd(reinterpret_cast<const double *>(baseFactors + l)), vhi));
                        for (; l != lEnd; ++l)
                            twiddleFactors[base0 + l] = complexMultiply(baseFactors[l], hi1);
                        i = base0 + lEnd;
                    }
                }"""
s = s.replace(OLD, NEW, 1)
open(r"E:\lc_boost\work\md_v3.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_v3.cpp", f"{R}/src/md_v3.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_v3 src/md_v3.cpp 2>&1 | grep -E "error" | head -5; ls bin/md_v3 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-40:])

names = run(c, f"cd {R} && ls cases_md/*.in | sed 's#cases_md/##;s#\\.in$##'")[1].split()
bad = []
for nm in names:
    rc, o, e = run(c, f"cd {R} && ./bin/md_v3 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o:
        bad.append(nm)
print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}")

def stat(binary, case):
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, "
                      f"-- ./bin/{binary} < cases_md/{case}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d

print("\n=== 三点: v1 vs v3 (5 rep min) ===")
for cs in ["fft_killer_01", "large_small_00", "max_max_06"]:
    a = stat("md_base", cs)
    b = stat("md_v3", cs)
    print(f"  {cs:16s} v1 cyc={a.get('cycles',0)/1e6:7.2f}M | v3 cyc={b.get('cycles',0)/1e6:7.2f}M "
          f"{(b.get('cycles',0)-a.get('cycles',0))/a.get('cycles',0)*100:+6.2f}%  "
          f"ins {a.get('instructions',0)/1e6:.1f}M->{b.get('instructions',0)/1e6:.1f}M")
c.close()
