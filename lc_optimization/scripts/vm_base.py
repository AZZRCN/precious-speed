"""通用基线脚本：上传 tar 包 + 源码，编译，逐 case 测 cycles/instructions。
用法: python vm_base.py <tgz> <remote_cases_dir> <src.cpp> <remote_binname>
"""
import sys, os, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

tgz, cdir, src, binname = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp()
sftp.put(tgz, f"{R}/upload.tgz")
sftp.put(src, f"{R}/src/{binname}.cpp")
sftp.close()
run(c, f"cd {R} && rm -rf {cdir} && mkdir -p {cdir} && tar xzf upload.tgz -C {cdir}")
rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{binname} src/{binname}.cpp 2>/dev/null; ls bin/{binname} 2>/dev/null || echo NOBIN", timeout=900)
if "NOBIN" in out:
    print("BUILD FAIL"); sys.exit(1)
rc, out, err = run(c, f"cd {R} && ls {cdir}/*.in", timeout=120)
cases = [l.split("/")[-1][:-3] for l in out.split() if l.endswith(".in")]
rows = []
for case in cases:
    best = {}
    for i in range(3):
        rc, o, e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults -x, -- ./bin/{binname} < {cdir}/{case}.in > /dev/null", timeout=900)
        for line in e.splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
    rows.append((case, best.get("cycles", 0), best.get("instructions", 0), best.get("page-faults", 0)))
rows.sort(key=lambda r: -r[1])
print(f"{'case':26s} {'cycles':>14s} {'ins':>14s} {'faults':>7s} {'ms@3.3G':>8s}")
for n, cy, ins, f in rows:
    print(f"{n:26s} {cy:14,d} {ins:14,d} {f:7,d} {cy/3.3e6:8.2f}")
with open(rf"E:\lc_boost\work\base_{binname}.csv", "w") as fh:
    for n, cy, ins, f in rows:
        fh.write(f"{n},{cy},{ins},{f}\n")
c.close()
