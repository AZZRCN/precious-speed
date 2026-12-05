import sys, os, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R = "/home/azzr/lc"
for name in sys.argv[1:]:
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -DBENCH -o bin/b_{name} src/{name}.cpp 2>&1 | head -5; echo RC=$?")
    if "RC=0" not in out:
        print("BUILD FAIL", name, out); continue
    # K=10 internal repetitions
    rc, out, err = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/b_{name} cases/small_00.in /dev/null 10", timeout=600)
    cy = re.search(r"(\d+),,cycles", err).group(1)
    ins = re.search(r"(\d+),,instructions", err).group(1)
    cy = int(cy) // 10
    ins = int(ins) // 10
    print(f"{name:14s} compute: {cy:12,d} cycles  {ins:12,d} ins  IPC={ins/cy:.2f}  cyc/case={cy/160000:.1f}  ins/case={ins/160000:.1f}")
c.close()
