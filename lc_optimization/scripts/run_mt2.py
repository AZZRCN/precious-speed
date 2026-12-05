import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")


def wall(binary, cores, case):
    cmd = (f"cd {R} && for i in 1 2 3 4 5 6 7 8 9; do "
           f"TIMEFORMAT=%R; {{ time taskset -c {cores} ./bin/{binary} < cases_mh/{case}.in > /dev/null; }} 2>&1; done")
    rc, o, e = run(c, cmd, timeout=900)
    v = []
    for x in o.split():
        try:
            f = float(x)
            if 0 < f < 60:
                v.append(f)
        except ValueError:
            pass
    return (min(v), sorted(v)[len(v) // 2]) if v else (0.0, 0.0)


for case in ["fft_killer_00", "max_max_00"]:
    print(f"=== {case} (9 rep) ===")
    r = {}
    for b, co, lab in [("deliver_v6b", "0", "v6b_1c"), ("mt", "0", "mt_1c"),
                       ("mt", "0,1", "mt_2c"), ("mt", "0,1,2", "mt_3c")]:
        mn, md = wall(b, co, case)
        r[lab] = (mn, md)
        print(f"  {lab:8s} min={mn*1000:6.2f}ms  med={md*1000:6.2f}ms")
    base = r["v6b_1c"][0]
    print("  vs v6b_1c:", "  ".join(f"{k}={base / v:.2f}x" for k, (v, _) in r.items()))
    print("  mt_2c vs mt_1c: %.2fx" % (r["mt_1c"][0] / r["mt_2c"][0] if r["mt_2c"][0] else 0))
c.close()
