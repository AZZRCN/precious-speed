import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
s = open(r"E:\precious_speed\BEST_20260913\MUL.CPP", encoding="utf-8", errors="replace").read()

# 1) chunkSize -> next power of 2 >= other.length (AVX2 不平衡路径)
OLD1 = "            const std::uint32_t chunkSize = other.length;\n            UnsignedInteger result(length + other.length, length + other.length);"
assert OLD1 in s, "site1"
NEW1 = ("            // chunk 取 >= other.length 的最小 2 的幂: transformLength 不变 (2*chunkSize 正好是 2 的幂,\n"
        "            // 填充率 1.0), 但每个 chunk 装更多 limb => chunk 数量减少 ~25-31% => FFT 次数同比例减少。\n"
        "            const std::uint32_t chunkSize = 1u << (detail::log2(other.length - 1) + 1);\n"
        "            UnsignedInteger result(length + other.length, length + other.length);")
s = s.replace(OLD1, NEW1, 1)

# 2) cachedSecond 尾部清零: 从 other.length 开始 (覆盖 [other.length, chunkSize) 这段新填充区)
OLD2 = "            std::memset(cachedSecond + chunkSize, 0, (transformLength - chunkSize) * sizeof(__m128d));\n            for (std::uint32_t i = 0; i != chunkSize; ++i) {"
assert OLD2 in s, "site2"
NEW2 = ("            std::memset(cachedSecond + other.length, 0, (transformLength - other.length) * sizeof(__m128d));\n"
        "            for (std::uint32_t i = 0; i != other.length; ++i) {")
s = s.replace(OLD2, NEW2, 1)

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

print("\n=== 四点: v1 vs v3 ===")
for cs in ["large_small_00", "max_max_06", "max_max_07", "fft_killer_01"]:
    a = stat("md_base", cs)
    b = stat("md_v3", cs)
    ca, cb = a.get("cycles", 0), b.get("cycles", 0)
    ia, ib = a.get("instructions", 0), b.get("instructions", 0)
    print(f"  {cs:16s} cyc {ca/1e6:6.2f}M->{cb/1e6:6.2f}M ({(cb-ca)/ca*100:+6.2f}%)  "
          f"ins {ia/1e6:6.1f}M->{ib/1e6:6.1f}M ({(ib-ia)/ia*100:+6.2f}%)")
c.close()
