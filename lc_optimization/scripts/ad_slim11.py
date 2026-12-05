import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print("=== which reloc references __gxx_personality_v0 ===")
print(sh(f"cd {R} && readelf -r bin/slim2 2>/dev/null | grep -i gxx | head; echo ---; readelf -SW bin/slim2 | grep -iE 'except|eh_frame'"))
print("=== diagnostic: build with -fno-exceptions ===")
print(sh(f"cd {R} && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -fno-exceptions -o bin/slim2nx src/slim2.cpp 2>&1|head -5; ls bin/slim2nx; ldd bin/slim2nx"))
for b in ["slim2nx", "slim2"]:
    best = 1 << 62
    for i in range(5):
        o2 = sh(f"cd {R} && printf '0\\n' | taskset -c 0 perf stat -e cycles -x, -- ./bin/{b} 2>&1 | grep cycles")
        for l in o2.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best = min(best, int(p[0]))
    print(b, "startup = %d (%.3f M)" % (best, best / 1e6))
c.close()
