import sys, os, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

CASES = ["small_00", "large_small_00", "max_max_00", "medium_00", "carry_chain_00", "power_00"]


def quick(c, R, name, cases, reps=7):
    res = {}
    for case in cases:
        best = None
        for i in range(reps):
            rc, out, err = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/{name} < cases/{case}.in > /dev/null", timeout=300)
            m = re.search(r"(\d+),,cycles", err + out)
            if m:
                cy = int(m.group(1))
                best = cy if best is None else min(best, cy)
        res[case] = best
    return res


if __name__ == "__main__":
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    reps = 7
    cases = CASES
    c = connect()
    R = "/home/azzr/lc"
    sftp = c.open_sftp()
    for f in files:
        name = os.path.basename(f)[:-4]
        sftp.put(f, f"{R}/src/{name}.cpp")
        rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{name} src/{name}.cpp 2>&1 | head -6; echo RC=$?")
        if "RC=0" not in out:
            print("BUILD FAIL", name, out, err); continue
        r = quick(c, R, name, cases, reps)
        print(f"{name:14s} " + "  ".join(f"{k}={v/1e6:.2f}" if v else f"{k}=?" for k, v in r.items()), flush=True)
    sftp.close()
    c.close()
