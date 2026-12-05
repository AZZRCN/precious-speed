import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

base = open(r"E:\precious_speed\BEST_20260913\DIV.CPP", encoding="utf-8").read()
assert "#define INV_NEWTON_BASE_THRESHOLD 64" in base
c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for v in [32, 128]:
    s = base.replace("#define INV_NEWTON_BASE_THRESHOLD 64", f"#define INV_NEWTON_BASE_THRESHOLD {v}")
    p = rf"D:\lc_bench\dd_inv{v}.cpp"
    open(p, "w", encoding="utf-8").write(s)
    n = f"dd_inv{v}"
    sftp.put(p, f"{R}/src/{n}.cpp")
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{n} src/{n}.cpp 2>/dev/null; ls bin/{n} 2>/dev/null || echo NOBIN", timeout=1800)
    if "NOBIN" in out:
        print(n, "BUILD FAIL", flush=True); continue
    bad = []
    for case in ["r_nearly_zero_01", "burnikel_ziegler_bound_02", "small_00"]:
        rc, o, e = run(c, f"cd {R} && ./bin/{n} < cases_dd/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dd/{case}.out && echo OK || echo BAD", timeout=900)
        if o.strip().splitlines()[-1] != "OK":
            bad.append(case)
    best = {}
    for case in ["r_nearly_zero_01", "burnikel_ziegler_bound_02"]:
        for i in range(3):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{n} < cases_dd/{case}.in > /dev/null", timeout=900)
            for line in e.splitlines():
                pp = line.split(",")
                if len(pp) >= 3 and pp[0].isdigit():
                    best[case] = min(best.get(case, 1 << 62), int(pp[0]))
    print(f"{n:12s} rnz01={best.get('r_nearly_zero_01',0):>12,d} bz02={best.get('burnikel_ziegler_bound_02',0):>12,d} BAD={bad}", flush=True)
sftp.close(); c.close()
