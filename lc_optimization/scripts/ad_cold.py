import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


# variant A: cold + section
src = open(r"E:\lc_boost\work\adddec_v6.cpp", encoding="latin-1").read()
srcA = src.replace("    __attribute__((noinline)) static char *emitLong(",
                   '    __attribute__((noinline, cold, section(".text.unlikely"))) static char *emitLong(')
assert srcA != src
with c.open_sftp().open(f"{R}/src/v6cold.cpp", "w") as f:
    f.write(srcA)
c.open_sftp().close()
# variant B: -falign-functions=64 (diagnostic only)
sh(f"cd {R} && rm -f bin/v6cold; g++ {F} -o bin/v6cold src/v6cold.cpp 2>&1|head -3; ls bin/v6cold")
sh(f"cd {R} && rm -f bin/v6al2; g++ {F} -falign-functions=64 -falign-loops=32 -o bin/v6al2 src/v6.cpp 2>&1|head -3; ls bin/v6al2")

for b in ["v5final", "v6b", "v6cold", "v6al2"]:
    best = {}
    for i in range(7):
        o = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,branch-misses -x, -- ./bin/{b} < cases_ad/small_00.in > /dev/null")
        for l in o.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("%-8s cyc=%.3fM ins=%.3fM brm=%d" % (b, best.get('cycles', 0)/1e6, best.get('instructions', 0)/1e6, best.get('branch-misses', 0)))
c.close()
