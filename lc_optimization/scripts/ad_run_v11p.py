import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
names = ["o3", "o3u", "o3uv", "o3uf"]


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


for n in names:
    put(c, rf"E:\lc_boost\work\adddec_v11_{n}.cpp", f"{R}/src/v11{n}.cpp")
    o = sh(f"cd {R} && rm -f bin/v11{n}; g++ {F} -o bin/v11{n} src/v11{n}.cpp 2>&1|head -4; ls bin/v11{n}")
    if "No such" in o:
        print(n, "BUILD FAIL:", o[:200])
print("built")
for b in ["v10", "v11o3", "v11o3u", "v11o3uv", "v11o3uf"]:
    o = sh(f"cd {R} && test -x bin/{b} && echo yes")
    if "yes" not in o:
        continue
    # AC first
    ac = sh(f"cd {R} && n=0; bad=0; for f in cases_ad/*.in; do t=$(basename $f .in); ./bin/{b} < $f > /tmp/q.txt 2>/dev/null; if cmp -s /tmp/q.txt cases_ad/$t.out; then n=$((n+1)); else bad=$((bad+1)); fi; done; echo \"$n/$((n+bad))\"")
    best = {}
    for i in range(5):
        o2 = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} < cases_ad/small_00.in > /dev/null")
        for l in o2.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("%-9s AC=%-7s cyc=%7.3fM ins=%7.3fM" % (b, ac.strip(), best.get('cycles', 0)/1e6, best.get('instructions', 0)/1e6), flush=True)
c.close()
