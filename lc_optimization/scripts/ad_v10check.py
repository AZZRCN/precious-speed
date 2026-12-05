import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
put(c, r"E:\lc_boost\work\adddec_v10.cpp", f"{R}/src/v10.cpp")
run(c, "pkill -9 -f 'bin/v10' ; true", quiet=True)
print(run(c, f"cd {R} && rm -f bin/v10; g++ {F} -o bin/v10 src/v10.cpp 2>&1|head -5; ldd bin/v10|head -3; nm -u bin/v10 | grep -E 'GLIBCXX|CXXABI' || echo NO_LIBSTDCXX", timeout=900)[1])
o = run(c, f"cd {R} && for f in cases_ad/*.in; do n=$(basename $f .in); ./bin/v10 < $f > /tmp/v10_$n.txt 2>/dev/null; cmp -s /tmp/v10_$n.txt cases_ad/$n.out && echo OK $n || echo BAD $n; done", timeout=1800)[1]
print("AC:", len([l for l in o.splitlines() if l.startswith("OK")]), "/22", [l for l in o.splitlines() if l.startswith("BAD")])
o = run(c, f"cd {R} && for n in small_00 max_max_00 large_00 medium_00 example_00 sum_zero_00 carry_chain_00 large_small_00; do cat cases_ad/$n.in | ./bin/v10 > /tmp/v10p.txt 2>/dev/null; cmp -s /tmp/v10p.txt cases_ad/$n.out && echo PIPE_OK $n || echo PIPE_BAD $n; done", timeout=1800)[1]
print(o)
sftp = c.open_sftp()
with sftp.open(f"{R}/src/advd_run.py", "r") as f:
    t = f.read().decode()
t = re.sub(r'BINS = \[[^\]]*\]', 'BINS = ["v10", "adddec_orig"]', t)
with sftp.open(f"{R}/src/advd_run.py", "w") as f:
    f.write(t)
sftp.close()
rc, o2, e2 = run(c, f"cd {R} && python3 src/advd_run.py", timeout=3600)
print(o2[-300:], "RC", rc)
o3 = run(c, f"cd {R} && /usr/bin/time -v ./bin/v10 < cases_ad/small_00.in > /dev/null 2>/tmp/tv10.txt; grep 'Maximum resident' /tmp/tv10.txt", timeout=900)[1]
print(o3)
c.close()
