import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
put(c, r"E:\lc_boost\work\adddec_v12.cpp", f"{R}/src/v12b.cpp")
run(c, "pkill -9 -f 'bin/v12b' ; true", quiet=True)
print(run(c, f"cd {R} && rm -f bin/v12b; g++ {F} -o bin/v12b src/v12b.cpp 2>&1|head -5; ls bin/v12b", timeout=900)[1])
o = run(c, f"cd {R} && for f in cases_ad/*.in; do n=$(basename $f .in); ./bin/v12b < $f > /tmp/v12b_$n.txt 2>/dev/null; cmp -s /tmp/v12b_$n.txt cases_ad/$n.out && echo OK $n || echo BAD $n; done", timeout=1800)[1]
bad = [l for l in o.splitlines() if l.startswith('BAD')]
print("AC file-mode:", len([l for l in o.splitlines() if l.startswith('OK')]), "/22", bad)
o = run(c, f"cd {R} && for n in small_00 max_max_00 large_00 medium_00 example_00 sum_zero_00 carry_chain_00 large_small_00; do cat cases_ad/$n.in | ./bin/v12b > /tmp/v12p.txt 2>/dev/null; cmp -s /tmp/v12p.txt cases_ad/$n.out && echo PIPE_OK $n || echo PIPE_BAD $n; done", timeout=1800)[1]
print(o)
c.close()
