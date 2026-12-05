import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print("=== ldd ===")
print(sh(f"cd {R} && ldd bin/slim2"))
print("=== undefined CXX/GLIBCXX/new/delete ===")
print(sh(f"cd {R} && nm -u bin/slim2 | grep -E 'GLIBCXX|CXXABI|_Znwm|_ZdlPv|__cxa|gxx_personality' || echo NONE"))
print("=== ctors / size ===")
print(sh(f"cd {R} && echo -n 'ctors: '; nm -C bin/slim2 | grep -c '_GLOBAL__sub_I'; ls -la bin/slim2 bin/v4final"))
print("=== startup (T=0) ===")
for b in ["slim2", "v4final"]:
    best = 1 << 62
    for i in range(5):
        o2 = sh(f"cd {R} && printf '0\\n' | taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} 2>&1 | grep cycles")
        for l in o2.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best = min(best, int(p[0]))
    print(b, "startup = %d (%.3f M)" % (best, best / 1e6))
c.close()
