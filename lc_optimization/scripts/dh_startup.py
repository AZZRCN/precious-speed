import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
import os
loc = [f for f in os.listdir(r"E:\lc_boost\deliver") if "DIV_HEX" in f]
print("deliver:", loc)
src = r"E:\lc_boost\deliver\DIV_HEX_v4.cpp"
put(c, src, f"{R}/src/dh_v4.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/dh_v4 src/dh_v4.cpp 2>&1 | grep -E "error" | head -4; ls bin/dh_v4 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-150:])
if "BUILD_OK" in o:
    run(c, "printf '0\\n' > /tmp/t0.in")
    print("--- T=0 (5 rep min) ---")
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles -x, -- ./bin/dh_v4 < /tmp/t0.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=300)
    cy = min(int(l.split(",")[0]) for l in (o + e).splitlines() if len(l.split(",")) >= 3 and l.split(",")[0].isdigit())
    print("T=0 cycles:", f"{cy:,}")
    print("--- ldd / 符号 ---")
    print(run(c, f"cd {R} && ldd bin/dh_v4 | awk '{{print $1}}' | tr '\\n' ' '; echo; "
                 f"echo -n 'libgcc/int128 符号: '; nm -u bin/dh_v4 | grep -cE '__udivti3|__divti3|__umodti3|__udivdi3|__divdi3'; "
                 f"nm -u bin/dh_v4 | grep -E '__udivti3|__divti3|__umodti3|__udivdi3|__divdi3|__gcc' | head -5; "
                 f"echo -n 'GLIBCXX/CXXABI: '; nm -u bin/dh_v4 | grep -cE 'GLIBCXX|CXXABI'; "
                 f"echo -n 'libm 符号: '; nm -u bin/dh_v4 | grep -cE ' (sin|cos|pow|exp|log|sqrt)'")[1].strip()[:800])
c.close()
