import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/dh_p")
s = open(r"E:\lc_boost\deliver\DIV_HEX_v4.cpp", encoding="utf-8").read()
# 探针: 用本地桩替换 __udivti3（结果故意错，只测启动成本）
STUB = '''
extern "C" __attribute__((used, noinline)) unsigned __int128 __udivti3(unsigned __int128 a, unsigned __int128 b) { (void)b; return a; }
'''
i = s.find("int main()")
s = s[:i] + STUB + "\n" + s[i:]
open(r"E:\lc_boost\work\dh_p.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\dh_p.cpp", f"{R}/src/dh_p.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/dh_p src/dh_p.cpp 2>&1 | grep -E "error" | head -4; ls bin/dh_p 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-150:])
if "BUILD_OK" in o:
    print("ldd:", run(c, f"cd {R} && ldd bin/dh_p | wc -l; ldd bin/dh_p | awk '{{print $1}}' | tr '\\n' ' '")[1].strip()[:140])
    rc, o, e = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles -x, -- ./bin/dh_p < /tmp/t0.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=300)
    cy = min(int(l.split(",")[0]) for l in (o + e).splitlines() if len(l.split(",")) >= 3 and l.split(",")[0].isdigit())
    print(f"T=0 (stub __udivti3): {cy:,}  vs 原件 1,753,284  => Δ={cy-1753284:+,} cycles")
c.close()
