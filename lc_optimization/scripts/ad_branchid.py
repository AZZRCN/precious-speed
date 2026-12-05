import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
src = open(r"E:\lc_boost\work\adddec_v6.cpp", encoding="latin-1").read()


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


variants = {}
# t1: force the 17-18 branch to the merged parse (wrong for 17-18, timing only)
v = src.replace("if (__builtin_expect((diga | digb) <= 16, 1)) {", "if (true) {")
assert v != src
variants["v6t1"] = v
# t2: force the batch acceptance
v = src.replace("if (isp1 < inl1 && isp2 < inl2) {", "if (true) {")
assert v != src
variants["v6t2"] = v
# t3: force both
v = variants["v6t1"].replace("if (isp1 < inl1 && isp2 < inl2) {", "if (true) {")
variants["v6t3"] = v

for name, s in variants.items():
    with c.open_sftp().open(f"{R}/src/{name}.cpp", "w") as f:
        f.write(s)
c.open_sftp().close()
for name in variants:
    sh(f"cd {R} && rm -f bin/{name}; g++ {F} -o bin/{name} src/{name}.cpp 2>&1|head -3; ls bin/{name}")
for b in ["v5final", "v6b", "v6t1", "v6t2", "v6t3"]:
    best = {}
    for i in range(5):
        o = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,branch-misses -x, -- ./bin/{b} < cases_ad/small_00.in > /dev/null")
        for l in o.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("%-8s cyc=%.3fM brm=%d" % (b, best.get('cycles', 0)/1e6, best.get('branch-misses', 0)))
c.close()
