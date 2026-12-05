import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


for case in ["r_nearly_zero_01", "burnikel_ziegler_bound_00"]:
    best = {}
    for i in range(3):
        o = sh(f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/divdec_orig < cases_dd/{case}.in > /dev/null")
        for l in o.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    ipc = best.get('instructions', 0) / best.get('cycles', 1)
    print("%-24s cyc=%7.2fM ins=%7.2fM IPC=%.2f" % (case, best.get('cycles', 0)/1e6, best.get('instructions', 0)/1e6, ipc))
o = sh(f"cd {R} && /usr/bin/time -v ./bin/divdec_orig < cases_dd/r_nearly_zero_01.in > /dev/null 2>/tmp/tv2.txt; grep -E 'Maximum resident|Elapsed' /tmp/tv2.txt")
print(o.strip())
# 26-case AC with the reference binary
o = sh(f"cd {R} && n=0; bad=0; for f in cases_dd/*.in; do b=$(basename $f .in); ./bin/divdec_orig < $f > /tmp/dd_$b.txt 2>/dev/null; if cmp -s /tmp/dd_$b.txt cases_dd/$b.out; then n=$((n+1)); else bad=$((bad+1)); echo BAD $b; fi; done; echo \"AC $n / $((n+bad))\"", timeout=3600)
print(o[-500:])
c.close()
