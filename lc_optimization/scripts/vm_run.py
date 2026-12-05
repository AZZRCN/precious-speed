import sys, os, re, statistics
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
for f in sys.argv[1:]:
    name = os.path.basename(f)[:-4]
    sftp.put(f, f"{R}/src/{name}.cpp")
    rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{name} src/{name}.cpp 2>&1 | head -8; echo RC=$?")
    print(("BUILD OK " if "RC=0" in out else "BUILD FAIL ") + name)
    if "RC=0" not in out:
        print(out, err); continue
    for case in ["small_00", "large_small_00", "max_max_00", "medium_00"]:
        vals = []
        for i in range(7):
            rc, o2, e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/{name} < cases/{case}.in > /dev/null", timeout=300)
            m = re.search(r"(\d+),,cycles", e2)
            if m: vals.append(int(m.group(1)))
        if vals:
            print(f"   {case:16s} min={min(vals):,d}  ({min(vals)/3.3e9*1000:.2f} ms @3.3GHz)")
        else:
            print(f"   {case:16s} FAIL")
sftp.close(); c.close()
