import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

src = open(r"E:\precious_speed\BEST_20260913\MUL HEX.CPP", encoding="utf-8").read()
# variant A: add tune=znver3 pragma
a = '#pragma GCC target("tune=znver3")\n' + src
open(r"D:\lc_bench\mulhex_tune.cpp", "w", encoding="utf-8").write(a)
# variant B: mmap input (replace read(2) full read) -- only if a simple marker exists
open(r"D:\lc_bench\mulhex_orig.cpp", "w", encoding="utf-8").write(src)

c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for f, n in [(r"D:\lc_bench\mulhex_orig.cpp", "mulhex_orig"), (r"D:\lc_bench\mulhex_tune.cpp", "mulhex_tune")]:
    sftp.put(f, f"{R}/src/{n}.cpp")
sftp.close()
for n in ["mulhex_orig", "mulhex_tune"]:
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{n} src/{n}.cpp 2>&1 | head -4; echo RC=$?")
    print(n, "build:", "OK" if "RC=0" in out else "FAIL")
    best = {}
    for i in range(3):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{n} < cases_mh/fft_killer_00.in > /dev/null", timeout=600)
        for line in e.splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print(f"   fft_killer_00 cycles={best.get('cycles',0):,d} ins={best.get('instructions',0):,d}")
c.close()
