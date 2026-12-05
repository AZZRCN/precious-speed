import hashlib
import shutil
import sys

sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

shutil.copyfile(r"E:\lc_boost\work\adddec_v10.cpp", r"E:\lc_boost\deliver\ADD_DEC_v10.cpp")
h = hashlib.sha256(open(r"E:\lc_boost\deliver\ADD_DEC_v10.cpp", "rb").read()).hexdigest()
n = len(open(r"E:\lc_boost\deliver\ADD_DEC_v10.cpp", "rb").read())
lines = open(r"E:\lc_boost\deliver\ADD_DEC_v10.cpp", encoding="latin-1").read().count("\n")
print("delivered ADD_DEC_v10.cpp sha256", h, "size", n, "lines", lines)

c = connect()
R = "/home/azzr/lc"
for case in ["small_00", "max_max_00"]:
    best = {}
    for i in range(7):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/v10 < cases_ad/{case}.in > /dev/null", timeout=900, quiet=True)
        for l in e.splitlines():
            p = l.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    print(case, "cyc=%.3fM ins=%.3fM IPC=%.2f" % (best['cycles']/1e6, best['instructions']/1e6, best['instructions']/best['cycles']))
rc, o, e = run(c, f"cd {R} && /usr/bin/time -v ./bin/v10 < cases_ad/small_00.in > /dev/null 2>/tmp/tv10.txt; grep -a 'Maximum resident' /tmp/tv10.txt", timeout=900, quiet=True)
print("peak RSS:", o.strip())
c.close()
