import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
sftp = c.open_sftp()
sftp.put(r"E:\lc_boost\deliver\ADD_DEC_v4.cpp", f"{R}/src/v4final.cpp")
sftp.close()
rc, o, e = run(c, f"cd {R} && rm -f bin/v4final; g++ {F} -o bin/v4final src/v4final.cpp 2>&1|head -5; ls bin/v4final", timeout=900)
print(o)
o = run(c, f"cd {R} && for f in cases_ad/*.in; do n=$(basename $f .in); ./bin/v4final < $f > /tmp/v4_$n.txt 2>/dev/null; cmp -s /tmp/v4_$n.txt cases_ad/$n.out || echo BAD $n; done; echo DONE24", timeout=1800)[1]
print("22-case check:", "ALL OK" if "BAD" not in o else o)
best = {}
for i in range(5):
    o2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults,branch-misses -x, -- ./bin/v4final < cases_ad/small_00.in > /dev/null", timeout=900, quiet=True)[2]
    for l in o2.splitlines():
        p = l.split(",")
        if len(p) >= 3 and p[0].isdigit():
            best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
print("v4final small_00: cyc=%.3fM ins=%.3fM flt=%d brm=%d" % (best['cycles']/1e6, best['instructions']/1e6, best.get('page-faults',0), best.get('branch-misses',0)))
c.close()
