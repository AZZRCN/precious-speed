import sys, re, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
BIND = ["length_ratio_integer_00", "length_ratio_integer_01", "a_max_b_random_02"]
CHK = ["length_ratio_integer_00", "length_ratio_integer_01", "a_max_b_random_02", "max_00", "medium_02"]


def build(c, s, name):
    p = rf"D:\lc_bench\{name}.cpp"
    open(p, "w", encoding="utf-8").write(s)
    sftp = c.open_sftp(); sftp.put(p, f"{R}/src/{name}.cpp"); sftp.close()
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/{name} src/{name}.cpp 2>&1 | grep -E 'error' | head -6; ls bin/{name} 2>/dev/null || echo NOBIN", timeout=1800)
    if "NOBIN" in out:
        print(out); return False
    return True


def check(c, name, cases):
    bad = []
    for case in cases:
        rc, o, e = run(c, f"cd {R} && ./bin/{name} < cases_dh/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dh/{case}.out && echo OK || echo BAD", timeout=900)
        if o.strip().splitlines()[-1:] != ["OK"]:
            bad.append(case)
    return bad


def measure(c, name, cases=None, reps=3):
    cases = cases or BIND
    best = {}
    for case in cases:
        for i in range(reps):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{name} < cases_dh/{case}.in > /dev/null", timeout=900)
            for line in e.splitlines():
                pp = line.split(",")
                if len(pp) >= 3 and pp[0].isdigit() and pp[2] in ("cycles", "instructions", "page-faults"):
                    k = (case, pp[2]); best[k] = min(best.get(k, 1 << 62), int(pp[0]))
    return best


def show(tag, best, cases=None, ref=None):
    cases = cases or BIND
    tot = 0; parts = []
    for case in cases:
        cy = best.get((case, "cycles")); ins = best.get((case, "instructions")); pf = best.get((case, "page-faults"))
        if cy: tot += cy
        d = ""
        if ref and ref.get((case, "cycles")) and cy:
            d = f"({(cy/ref[(case,'cycles')]-1)*100:+.1f}%)"
        parts.append(f"{case[:22]}={cy/1e6:7.2f}M{d}/{pf}pf")
    print(f"{tag:12s} " + "  ".join(parts) + f"  SUM={tot/1e6:.2f}M", flush=True)
    return tot
