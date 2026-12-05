import sys, os, re, time
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

FLAGS = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
BIND = ["length_ratio_integer_00", "length_ratio_integer_01", "a_max_b_random_02"]
R = "/home/azzr/lc"

def build(c, local, name):
    sftp = c.open_sftp()
    sftp.put(local, f"{R}/src/{name}.cpp")
    sftp.close()
    rc, out, err = run(c, f"cd {R} && g++ {FLAGS} -o bin/{name} src/{name}.cpp 2>&1 | head -20; ls bin/{name} 2>/dev/null || echo NOBIN", timeout=1200)
    ok = "NOBIN" not in out
    if not ok:
        print(out); print(err)
    return ok

def measure(c, name, cases=None, reps=3):
    cases = cases or BIND
    best = {}
    for case in cases:
        for i in range(reps):
            rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{name} < cases_dh/{case}.in > /dev/null", timeout=900)
            for line in e.splitlines():
                pp = line.split(",")
                if len(pp) >= 3 and pp[0].isdigit() and pp[2] in ("cycles","instructions","page-faults"):
                    k = (case, pp[2])
                    best[k] = min(best.get(k, 1 << 62), int(pp[0]))
    return best

def show(tag, best, cases=None):
    cases = cases or BIND
    tot = 0
    parts = []
    for case in cases:
        cy = best.get((case, "cycles"))
        ins = best.get((case, "instructions"))
        pf = best.get((case, "page-faults"))
        if cy: tot += cy
        parts.append(f"{case[:24]}={cy/1e6:7.2f}M/{ins/1e6:6.1f}Mi/{pf}")
    print(f"{tag:14s} " + "  ".join(parts) + (f"  SUM={tot/1e6:.2f}M" if cases == BIND else ""), flush=True)

if __name__ == "__main__":
    c = connect()
    for local in sys.argv[1:]:
        name = os.path.basename(local)[:-4]
        if not build(c, local, name):
            print(name, "BUILD FAIL"); continue
        show(name, measure(c, name))
    c.close()
