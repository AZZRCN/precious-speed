import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print(sh(f"cd {R} && ldd bin/slim3; echo ---; nm -u bin/slim3 | grep -E 'GLIBCXX|CXXABI|gxx' || echo NONE"))
best = 1 << 62
for i in range(5):
    o2 = sh(f"cd {R} && printf '0\\n' | taskset -c 0 perf stat -e cycles -x, -- ./bin/slim3 2>&1 | grep cycles")
    for l in o2.splitlines():
        p = l.split(",")
        if len(p) >= 3 and p[0].isdigit():
            best = min(best, int(p[0]))
print("slim3 startup = %d (%.3f M)" % (best, best / 1e6))
c.close()
