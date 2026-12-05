import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


run(c, "pkill -9 -f 'lc/bin/' ; true", quiet=True)
for b in ["adddec_orig", "ad_base", "adddec_v1"]:
    o = sh(f"cd {R} && ls -la bin/{b} 2>/dev/null || echo MISSING")
    best = {}
    for i in range(5):
        o2 = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults,branch-misses -x, -- ./bin/{b} < cases_ad/small_00.in > /dev/null")
        for l in o2.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print("%-14s cyc=%.3fM ins=%.3fM flt=%d brm=%d" % (b, best.get('cycles', 0) / 1e6, best.get('instructions', 0) / 1e6, best.get('page-faults', 0), best.get('branch-misses', 0)))
c.close()
