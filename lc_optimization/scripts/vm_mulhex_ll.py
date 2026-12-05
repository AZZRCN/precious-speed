import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

base = open(r"E:\precious_speed\BEST_20260913\MUL HEX.CPP", encoding="utf-8").read()
assert "#define FFT_LEAF_LOG 11" in base
c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for ll in [9, 10, 12, 13]:
    s = base.replace("#define FFT_LEAF_LOG 11", f"#define FFT_LEAF_LOG {ll}")
    p = rf"D:\lc_bench\mulhex_ll{ll}.cpp"
    open(p, "w", encoding="utf-8").write(s)
    n = f"mulhex_ll{ll}"
    sftp.put(p, f"{R}/src/{n}.cpp")
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{n} src/{n}.cpp 2>&1 | head -3; echo RC=$?")
    if "RC=0" not in out:
        print(n, "BUILD FAIL", out[:200]); continue
    best = {}
    for case in ["fft_killer_00", "max_max_00"]:
        for i in range(3):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{n} < cases_mh/{case}.in > /dev/null", timeout=600)
            for line in e.splitlines():
                p2 = line.split(",")
                if len(p2) >= 3 and p2[0].isdigit():
                    key = (case, p2[2])
                    best[key] = min(best.get(key, 1 << 62), int(p2[0]))
    print(f"{n:14s} fft_killer_00={best.get(('fft_killer_00','cycles'),0):>12,d}  max_max_00={best.get(('max_max_00','cycles'),0):>12,d}")
sftp.close(); c.close()
