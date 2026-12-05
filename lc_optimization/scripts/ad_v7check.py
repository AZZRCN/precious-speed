import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
put(c, r"E:\lc_boost\work\adddec_v7.cpp", f"{R}/src/v7.cpp")
run(c, "pkill -9 -f 'bin/v7' ; true", quiet=True)
print(run(c, f"cd {R} && rm -f bin/v7; g++ {F} -o bin/v7 src/v7.cpp 2>&1|head -5; ls -la bin/v7; ldd bin/v7; nm -u bin/v7 | grep -E 'GLIBCXX|CXXABI|gxx' || echo NO_LIBSTDCXX", timeout=900)[1])
o = run(c, f"cd {R} && for f in cases_ad/*.in; do n=$(basename $f .in); ./bin/v7 < $f > /tmp/v7_$n.txt 2>/dev/null; cmp -s /tmp/v7_$n.txt cases_ad/$n.out && echo OK $n || echo BAD $n; done", timeout=1800)[1]
print("AC file-mode:", len([l for l in o.splitlines() if l.startswith("OK")]), "/22", [l for l in o.splitlines() if l.startswith("BAD")])
o = run(c, f"cd {R} && for n in small_00 max_max_00 large_00 medium_00 example_00 sum_zero_00 carry_chain_00 large_small_00; do cat cases_ad/$n.in | ./bin/v7 > /tmp/v7p.txt 2>/dev/null; cmp -s /tmp/v7p.txt cases_ad/$n.out && echo PIPE_OK $n || echo PIPE_BAD $n; done", timeout=1800)[1]
print(o)
# adversarial
sftp = c.open_sftp()
with sftp.open(f"{R}/src/advd_run.py", "r") as f:
    t = f.read().decode()
t = re.sub(r'BINS = \[[^\]]*\]', 'BINS = ["v7", "adddec_orig"]', t)
with sftp.open(f"{R}/src/advd_run.py", "w") as f:
    f.write(t)
sftp.close()
rc, o2, e2 = run(c, f"cd {R} && python3 src/advd_run.py", timeout=3600)
print(o2[-500:])
print("adv RC", rc)
c.close()
