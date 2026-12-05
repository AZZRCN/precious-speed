import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


for b in ["v5final", "v6"]:
    best = 1 << 62
    for i in range(5):
        o = sh(f"cd {R} && printf '0\\n' | taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{b} 2>&1 | grep cycles")
        for l in o.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best = min(best, int(p[0]))
    print(b, "startup=%.3fM" % (best / 1e6))
# hot loop size comparison
for b in ["v5final", "v6"]:
    o = sh(f"cd {R} && objdump -d --no-show-raw-insn bin/{b} > /tmp/d_{b}.txt; wc -l /tmp/d_{b}.txt; nm -C --size-sort -S bin/{b} | tail -4")
    print(b, o)
c.close()
