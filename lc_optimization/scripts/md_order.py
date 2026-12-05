import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
base = open(r"E:\lc_boost\work\md_v13.cpp", encoding="utf-8").read()
# 看结尾
i = base.rfind("oflush(out);")
print("结尾片段:", repr(base[i-120:i+160]))
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"

variants = {}
# A 基线
variants["a_base"] = base
# B _exit(0)
b = base.replace("    oflush(out);\n", "    oflush(out);\n    _exit(0);\n", 1)
variants["b_exit"] = b
# C 写前预热输出缓冲（memset 已用部分）
cc = base.replace("    oflush(out);\n",
                  "    { const size_t used = size_t(out - outbuf); if (used) std::memset(outbuf, 0, used); }\n    oflush(out);\n", 1)
variants["c_prefault"] = cc
# D 写后 madvise 输出缓冲 + _exit
d = base.replace("    oflush(out);\n",
                 "    oflush(out);\n    madvise(oBuffer, sizeof(oBuffer), MADV_DONTNEED);\n    _exit(0);\n", 1)
variants["d_madv_exit"] = d

for tag, s in variants.items():
    if tag == "a_base":
        continue
    fn = f"{tag}.cpp"
    open(rf"E:\lc_boost\work\{fn}", "w", encoding="utf-8").write(s)
    put(c, rf"E:\lc_boost\work\{fn}", f"{R}/src/{fn}")
    rc, o, e = run(c, f'cd {R} && {CXX} -o bin/{tag} src/{fn} 2>&1 | grep -E "error" | head -3; ls bin/{tag} 2>/dev/null && echo OK', timeout=1800)
    print(f"  {tag}: {'OK' if 'OK' in o else o.strip()[-120:]}")

# AC 检查（4 个变体都过 21 点）
names = run(c, f"cd {R}/cases_md && ls *.in | sed s/.in$//")[1].split()
for tag in ["b_exit", "c_prefault", "d_madv_exit"]:
    bad = []
    for nm in names:
        rc, o2, e2 = run(c, f"cd {R} && ./bin/{tag} < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
        if "BAD" in o2:
            bad.append(nm)
    print(f"  AC {tag}: {len(names)-len(bad)}/{len(names)} bad={bad[:3]}")

# 10 rep 交错 A/B
print("--- max_max_06 10 rep 交错 ---")
bins = ["deliver_dec_v13", "b_exit", "c_prefault", "d_madv_exit"]
vals = {b: [] for b in bins}
for rep in range(10):
    for b in bins:
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} < cases_md/max_max_06.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt", timeout=600)
        v = [int(l.split(",")[0]) for l in (o + e).splitlines() if len(l.split(",")) >= 3 and l.split(",")[0].isdigit()]
        if v:
            vals[b].append(min(v))
for b in bins:
    v = sorted(vals[b])
    print(f"  {b:18s} min={v[0]/1e6:6.2f}M med={v[len(v)//2]/1e6:6.2f}M  (n={len(v)})")
c.close()
