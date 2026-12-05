import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
SRC = r"E:\precious_speed\BEST_20260913\MUL.CPP"
s = open(SRC, encoding="utf-8", errors="replace").read()

# 1) cachedFirst/cachedSecond (不平衡乘法缓存) -> allocZeroed
OLD = """            if (cachedSize < transformLength)
                delete[] cachedFirst, delete[] cachedSecond,
                cachedFirst = new __m128d[transformLength](),
                cachedSecond = new __m128d[transformLength](),
                cachedSize = transformLength;"""
assert OLD in s
NEW = """            if (cachedSize < transformLength)
                cachedFirst = static_cast<__m128d*>(detail::allocZeroed(std::size_t(transformLength) * sizeof(__m128d))),
                cachedSecond = static_cast<__m128d*>(detail::allocZeroed(std::size_t(transformLength) * sizeof(__m128d))),
                cachedSize = transformLength;"""
s = s.replace(OLD, NEW, 1)

# 2) sqArray (平方路径) -> allocZeroed
OLD2 = """                delete[] sqArray, sqArray = new __m128d[transformLength](), sqAllocated = transformLength;"""
if OLD2 in s:
    s = s.replace(OLD2, """                sqArray = static_cast<__m128d*>(detail::allocZeroed(std::size_t(transformLength) * sizeof(__m128d))), sqAllocated = transformLength;""", 1)
    print("sqArray patched")

# 3) allocZeroed: 加 MADV_POPULATE_WRITE (若支持)
OLD3 = """                madvise(aligned, span, MADV_HUGEPAGE);
                return aligned;"""
assert OLD3 in s
NEW3 = """                madvise(aligned, span, MADV_HUGEPAGE);
#if defined(MADV_POPULATE_WRITE)
                madvise(aligned, span, MADV_POPULATE_WRITE);   // 一次系统调用预建页
#endif
                return aligned;"""
s = s.replace(OLD3, NEW3, 1)
open(r"E:\lc_boost\work\md2.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md2.cpp", f"{R}/src/md2.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md2 src/md2.cpp 2>&1 | grep -E "error" | head -5; ls bin/md2 2>/dev/null && echo BUILD_OK', timeout=900)
print("build:", o.strip()[-80:])

# 21 点 AC (cases_md)
rc, o, e = run(c, "cd " + R + " && ls cases_md/*.in | wc -l; ls cases_md/ | head -4")
print(o.strip())
bad = []
names = run(c, f"cd {R} && ls cases_md/*.in | sed 's#cases_md/##;s#.in##'")[1].split()
print("cases:", len(names))
for nm in names:
    rc, o, e = run(c, f"cd {R} && ./bin/md2 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o:
        bad.append(nm)
print(f"AC: {len(names)-len(bad)}/{len(names)}  bad={bad[:5]}")

def meas(binary, case="large_small_00"):
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3; do taskset -c 0 perf stat -e cycles,instructions,page-faults -x, "
                      f"-- ./bin/{binary} < cases_md/{case}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o + e).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d

for case in ["large_small_00", "max_max_07", "fft_killer_00"]:
    a = meas("md_base", case)
    b = meas("md2", case)
    print(f"  {case:16s} base cyc={a.get('cycles',0)/1e6:7.1f}M f={a.get('page-faults',0):5d} | "
          f"md2 cyc={b.get('cycles',0)/1e6:7.1f}M f={b.get('page-faults',0):5d} | "
          f"Δcyc={(b.get('cycles',0)-a.get('cycles',0))/a.get('cycles',0)*100:+.2f}%")
c.close()
