import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

base = open(r"E:\precious_speed\BEST_20260913\MUL HEX.CPP", encoding="utf-8").read()
c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
res = {}
for ll in [10, 12, 13]:
    s = base.replace("#define FFT_LEAF_LOG 11", f"#define FFT_LEAF_LOG {ll}")
    p = rf"D:\lc_bench\mulhex_ll{ll}.cpp"
    open(p, "w", encoding="utf-8").write(s)
    n = f"mulhex_ll{ll}"
    sftp.put(p, f"{R}/src/{n}.cpp")
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{n} src/{n}.cpp 2>/dev/null; ls bin/{n} 2>/dev/null || echo NOBIN", timeout=600)
    if "NOBIN" in out:
        print(n, "BUILD FAIL"); continue
    best = {}
    for case in ["fft_killer_00", "max_max_00"]:
        for i in range(3):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{n} < cases_mh/{case}.in > /dev/null", timeout=600)
            for line in e.splitlines():
                pp = line.split(",")
                if len(pp) >= 3 and pp[0].isdigit():
                    best[case] = min(best.get(case, 1 << 62), int(pp[0]))
    print(f"{n:14s} fft_killer_00={best.get('fft_killer_00',0):>12,d}  max_max_00={best.get('max_max_00',0):>12,d}", flush=True)
sftp.close(); c.close()
