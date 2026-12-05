import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
sftp = c.open_sftp()
sftp.put(r"E:\lc_boost\deliver\ADD_DEC_v5.cpp", f"{R}/src/v5final.cpp")
sftp.close()
print(run(c, f"cd {R} && rm -f bin/v5final; g++ {F} -o bin/v5final src/v5final.cpp 2>&1|head -5; ls bin/v5final", timeout=900)[1])
o = run(c, f"cd {R} && for f in cases_ad/*.in; do n=$(basename $f .in); ./bin/v5final < $f > /tmp/vf_$n.txt 2>/dev/null; cmp -s /tmp/vf_$n.txt cases_ad/$n.out || echo BAD $n; done; echo DONE", timeout=1800)[1]
print("22 AC:", "ALL OK" if "BAD" not in o else o)
best = {}
for i in range(7):
    o2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions,page-faults,branch-misses -x, -- ./bin/v5final < cases_ad/small_00.in > /dev/null", timeout=900, quiet=True)[2]
    for l in o2.splitlines():
        p = l.split(",")
        if len(p) >= 3 and p[0].isdigit():
            best[p[2]] = min(best.get(p[2], 1 << 62), int(p[0]))
print("v5final small_00: cyc=%.3fM ins=%.3fM flt=%d brm=%d" % (best['cycles']/1e6, best['instructions']/1e6, best.get('page-faults',0), best.get('branch-misses',0)))
print(run(c, f"cd {R} && ldd bin/v5final | wc -l; nm -u bin/v5final | grep -E 'GLIBCXX|CXXABI|gxx' || echo NO_LIBSTDCXX_SYMBOLS", timeout=600)[1])
c.close()
