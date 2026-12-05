import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


for b in ["slim6", "slim7"]:
    libs = sh(f"cd {R} && ldd bin/{b} | wc -l").strip()
    und = sh(f"cd {R} && nm -u bin/{b} | grep -E 'GLIBCXX|CXXABI|gxx' || echo NONE").strip()
    best = 1 << 62
    for i in range(5):
        o2 = sh(f"cd {R} && printf '0\\n' | taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} 2>&1 | grep cycles")
        for l in o2.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best = min(best, int(p[0]))
    print("%s libs=%s undef=%s startup=%.3fM" % (b, libs, und, best / 1e6))
    print(sh(f"cd {R} && ldd bin/{b}"))
c.close()
