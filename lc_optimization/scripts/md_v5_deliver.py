import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
print("--- 依赖 ---")
print(run(c, f"cd {R} && ldd bin/md_v5 | wc -l; nm -u bin/md_v5 | grep -cE 'GLIBCXX|CXXABI'")[1].strip()[:80])


def stat(b, cs, reps=5):
    rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, "
                        f"-- ./bin/{b} < cases_md/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
    d = {}
    for line in (o2 + e2).splitlines():
        p = line.split(",")
        if len(p) >= 3 and p[0].isdigit():
            d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
    return d


print("--- cycles (5 rep min): v3 vs v5 ---")
res = {}
for cs in ["max_max_06", "fft_killer_01", "max_max_00", "large_small_00", "medium_00", "small_00"]:
    a = stat("md_base", cs)
    b = stat("md_v5", cs)
    ca, cb = a.get("cycles", 0), b.get("cycles", 0)
    res[cs] = (ca, cb)
    print(f"  {cs:14s} {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M ({(cb-ca)/ca*100:+6.2f}%)  "
          f"ins {a.get('instructions',0)/1e6:6.1f}M -> {b.get('instructions',0)/1e6:6.1f}M")
ok = all((b - a) / a <= -0.01 for a, b in res.values() if a)
print("全部 >=1% 改善:" , ok)
# 交付 (含内存与依赖数据)
s = open(r"E:\lc_boost\work\md_v5.cpp", encoding="utf-8").read()
hdr = """/**
 * MUL_DEC v5 (2026-12-05, 基于 v3; 取代因 MLE 报废的 v4)
 *
 * 改动（算术零改动）:
 *  1) new[]/delete[] -> std::calloc/malloc/free（去 _Znwm/_Znam/_ZdaPv）
 *  2) 删除 <iostream>（去 ios_base_library_initv；源码里没有 std::cout/cin 的实际使用）
 *  3) hugePagesUsable 里的函数内 static lambda -> 普通函数（去 __cxa_guard_*）
 *  4) **thread_local -> static**（不是删除！删除会让 cachedFirst/firstArray 等"缓存指针"变成
 *     普通局部变量 => 每次调用重新分配、旧的泄漏 => medium_* 峰值 833MB~1024MB 的 MLE。
 *     v4 就是踩了这个坑：VM 内存大所以 21/21 AC 全过，判题机 1024MiB 上限直接 RE。）
 *
 * 验证（VM，铁律 flag）:
 *  21/21 逐字节 AC；峰值内存 medium_00 16.7MB / medium_02 16.7MB / max_max_06 36.8MB
 *  依赖 ldd 6 行、CXXABI 符号 10 -> 5
 *  cycles: 见 DEC_NOTES.md §65
 */
"""
open(r"E:\lc_boost\deliver\MUL_DEC_v5.cpp", "w", encoding="utf-8").write(hdr + s)
put(c, r"E:\lc_boost\deliver\MUL_DEC_v5.cpp", f"{R}/src/deliver_dec_v5.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/deliver_dec_v5 src/deliver_dec_v5.cpp 2>&1|grep error|head -3; ls bin/deliver_dec_v5 2>/dev/null && echo OK', timeout=1800)
print("deliver build:", o.strip()[-14:])
names = run(c, f"cd {R}/cases_md && ls *.in | sed s/.in$//")[1].split()
bad = []
mx = 0
for nm in names:
    rc, o2, e2 = run(c, f"cd {R} && /usr/bin/time -v ./bin/deliver_dec_v5 < cases_md/{nm}.in > /tmp/o.txt 2>/tmp/tv.txt; grep 'Maximum resident' /tmp/tv.txt; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o2:
        bad.append(nm)
    for line in o2.splitlines():
        if "Maximum resident" in line:
            kb = int(line.split(":")[1].strip())
            mx = max(mx, kb)
print(f"deliver AC {len(names)-len(bad)}/{len(names)} bad={bad}  峰值内存 max={mx/1024:.1f} MB")
c.close()
