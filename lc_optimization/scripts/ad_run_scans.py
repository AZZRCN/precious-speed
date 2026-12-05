import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
variants = ["v7nneg", "v7nsp", "v7nobatch", "v7nopf", "v7nscan"]


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


run(c, "pkill -9 -f 'bin/v7' ; true", quiet=True)
for n in variants:
    put(c, rf"E:\lc_boost\work\adddec_{n}.cpp", f"{R}/src/{n}.cpp")
    o = sh(f"cd {R} && rm -f bin/{n}; g++ {F} -o bin/{n} src/{n}.cpp 2>&1|head -3; ls bin/{n}")
    if "No such" in o:
        print(n, "BUILD FAIL", o[:300])
print("built")
for b in ["v7"] + variants:
    best = {}
    for i in range(5):
        o = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,branch-misses -x, -- ./bin/{b} < cases_ad/small_00.in > /dev/null")
        for l in o.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("%-10s cyc=%7.3fM ins=%6.2fM brm=%6d" % (b, best.get('cycles', 0) / 1e6,
          best.get('instructions', 0) / 1e6, best.get('branch-misses', 0)), flush=True)
c.close()
