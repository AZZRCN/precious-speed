import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
src = open(r"E:\lc_boost\work\adddec_v6.cpp", encoding="latin-1").read()
# pad INSIDE the fast path, right before the (diga|digb)<=16 branch
anchor = "        if (__builtin_expect((diga | digb) <= 16, 1)) {"
assert anchor in src

c = connect()


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


best_all = []
for n in range(0, 65, 4):
    pad = "" if n == 0 else '            __asm__ volatile(".fill %d,1,0x90");\n' % n
    s = src.replace(anchor, pad + anchor)
    name = "v6q%02d" % n
    with c.open_sftp().open(f"{R}/src/{name}.cpp", "w") as f:
        f.write(s)
    o = sh(f"cd {R} && rm -f bin/{name}; g++ {F} -o bin/{name} src/{name}.cpp 2>&1|head -3; ls bin/{name}")
    if "No such" in o:
        print(name, "BUILD FAIL", o[:200])
        continue
    best = {}
    for i in range(5):
        o2 = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,branch-misses -x, -- ./bin/{name} < cases_ad/small_00.in > /dev/null")
        for l in o2.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("%s pad=%2d  cyc=%.3fM  brm=%d" % (name, n, best.get('cycles', 0) / 1e6, best.get('branch-misses', 0)), flush=True)
    best_all.append((n, best.get('cycles', 1 << 62), best.get('branch-misses', 0)))
c.open_sftp().close()
print("BEST cyc:", min(best_all, key=lambda r: r[1]))
print("BEST brm:", min(best_all, key=lambda r: r[2]))
c.close()
