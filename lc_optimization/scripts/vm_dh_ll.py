import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

base = open(r"D:\lc_bench\divhex_mmap.cpp", encoding="utf-8").read()
assert "#define FFT_LEAF_LOG 13" in base
c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for ll in [11, 12, 14]:
    s = base.replace("#define FFT_LEAF_LOG 13", f"#define FFT_LEAF_LOG {ll}")
    p = rf"D:\lc_bench\dh_ll{ll}.cpp"
    open(p, "w", encoding="utf-8").write(s)
    n = f"dh_ll{ll}"
    sftp.put(p, f"{R}/src/{n}.cpp")
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{n} src/{n}.cpp 2>/dev/null; ls bin/{n} 2>/dev/null || echo NOBIN", timeout=900)
    if "NOBIN" in out:
        print(n, "BUILD FAIL"); continue
    bad = []
    for case in ["length_ratio_integer_00", "max_00", "small_00"]:
        rc, o, e = run(c, f"cd {R} && ./bin/{n} < cases_dh/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dh/{case}.out && echo OK || echo BAD", timeout=900)
        if o.strip().splitlines()[-1] != "OK":
            bad.append(case)
    best = {}
    for case in ["length_ratio_integer_00", "length_ratio_integer_01"]:
        for i in range(3):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{n} < cases_dh/{case}.in > /dev/null", timeout=900)
            for line in e.splitlines():
                pp = line.split(",")
                if len(pp) >= 3 and pp[0].isdigit():
                    best[case] = min(best.get(case, 1 << 62), int(pp[0]))
    print(f"{n:10s} lri00={best.get('length_ratio_integer_00',0):>12,d} lri01={best.get('length_ratio_integer_01',0):>12,d} BAD={bad}", flush=True)
sftp.close(); c.close()
