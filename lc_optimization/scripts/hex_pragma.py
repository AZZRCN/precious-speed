import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
base = open(r"E:\lc_boost\deliver\MUL_HEX_v6b.cpp", encoding="utf-8").read()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
# 插入点: 第一个 #include 之后
anchor = base.index("\n")
variants = {
    "v0_base": "",
    "v1_O3": '#pragma GCC optimize("O3")\n',
    "v2_unroll": '#pragma GCC optimize("O3","unroll-loops")\n',
    "v3_uvec": '#pragma GCC optimize("O3","unroll-loops","tree-vectorize")\n',
    "v4_uvecinline": '#pragma GCC optimize("O3","unroll-loops","tree-vectorize","inline-functions")\n',
}
names = run(c, f"cd {R}/cases_mh && ls *.in | sed s/.in$//")[1].split()
print("cases:", len(names))
for tag, pragma in variants.items():
    s = base if not pragma else (pragma + base)
    fn = f"{tag}.cpp"
    open(rf"E:\lc_boost\work\{fn}", "w", encoding="utf-8").write(s)
    put(c, rf"E:\lc_boost\work\{fn}", f"{R}/src/{fn}")
    rc, o, e = run(c, f'cd {R} && {CXX} -o bin/{tag} src/{fn} 2>&1 | grep -E "error" | head -3; ls bin/{tag} 2>/dev/null && echo OK', timeout=1800)
    if "OK" not in o:
        print(f"  {tag:14s} BUILD FAIL: {o.strip()[-120:]}")
        continue
    bad = []
    for nm in names:
        rc, o2, e2 = run(c, f"cd {R} && ./bin/{tag} < cases_mh/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_mh/{nm}.out && echo AC || echo BAD")
        if "BAD" in o2:
            bad.append(nm)
    def stat(b, cs):
        rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, "
                            f"-- ./bin/{b} < cases_mh/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
        d = {}
        for line in (o2 + e2).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit() and p[2] in ("cycles", "instructions"):
                d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
        return d
    a = stat("deliver_v6b", "fft_killer_00")
    b = stat(tag, "fft_killer_00")
    ca, cb = a.get("cycles", 1), b.get("cycles", 1)
    print(f"  {tag:14s} AC {len(names)-len(bad)}/{len(names)}  fk {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M "
          f"({(cb-ca)/ca*100:+6.2f}%)  ins {a.get('instructions',0)/1e6:6.1f}M -> {b.get('instructions',0)/1e6:6.1f}M  bad={bad[:3]}")
c.close()
