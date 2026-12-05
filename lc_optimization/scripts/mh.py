"""MUL_HEX helper: upload / build (iron-law flags) / check / measure."""
import sys, os, re, statistics, json, time
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"


def cases(c, cdir="cases_mh"):
    rc, out, err = run(c, f"cd {R} && ls {cdir}/*.in", timeout=120)
    return [l.split("/")[-1][:-3] for l in out.split() if l.endswith(".in")]


def build(c, local, name):
    put(c, local, f"{R}/src/{name}.cpp")
    cmd = (f"cd {R} && {CXX} -o bin/{name} src/{name}.cpp 2> /tmp/err_{name}.txt; "
           f"if [ -f bin/{name} ]; then echo BUILD_OK; else echo BUILD_FAIL; sed -n '1,25p' /tmp/err_{name}.txt; fi")
    rc, out, err = run(c, cmd, timeout=600)
    ok = "BUILD_OK" in out
    print(("[BUILD OK] " if ok else "[BUILD FAIL] ") + name)
    if not ok:
        print(out, err)
    return ok


def check(c, name, cs=None, cdir="cases_mh", verbose=False):
    if cs is None:
        cs = cases(c, cdir)
    bad = []
    for case in cs:
        cmd = (f"cd {R} && ./bin/{name} < {cdir}/{case}.in > /tmp/o_{name}.txt 2>/dev/null; "
               f"cmp -s /tmp/o_{name}.txt {cdir}/{case}.out && echo OK || echo BAD")
        rc, o, e = run(c, cmd, timeout=900)
        lines = [l for l in o.strip().splitlines() if l.strip()]
        st = lines[-1] if lines else "ERR"
        if st != "OK":
            bad.append((case, st))
            if verbose:
                print("   BAD", case, st)
    print(f"[CHECK {name}] {len(cs)-len(bad)}/{len(cs)} AC  bad={bad}")
    return len(bad) == 0


EV = "cycles,instructions,branches,branch-misses,L1-dcache-load-misses,page-faults"


def measure(c, name, case, reps=3, ev=EV, cdir="cases_mh"):
    vals = {}
    for i in range(reps):
        cmd = (f"cd {R} && taskset -c 0 perf stat -e {ev} -x, -- "
               f"./bin/{name} < {cdir}/{case}.in > /dev/null 2>/tmp/ps.txt; cat /tmp/ps.txt")
        rc, out, err = run(c, cmd, timeout=900, quiet=True)
        txt = out + err
        for line in txt.splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                vals.setdefault(p[2], []).append(int(p[0]))
    res = {k: min(v) for k, v in vals.items()}
    return res


if __name__ == "__main__":
    c = connect()
    if sys.argv[1] == "sizes":
        rc, out, err = run(c, "cd /home/azzr/lc && ls -l cases_mh/ | head -50")
        print(out)
    elif sys.argv[1] == "build":
        build(c, sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "check":
        check(c, sys.argv[2])
    elif sys.argv[1] == "measure":
        for case in sys.argv[4:]:
            r = measure(c, sys.argv[2], case, int(sys.argv[3]))
            print(case, r)
    c.close()
