import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
sftp = c.open_sftp()
sftp.put(r"E:\lc_boost\deliver\ADD_HEX_v31.cpp", f"{R}/src/final31.cpp")
sftp.close()
rc, o, e = run(c, f"cd {R} && g++ {F} -o bin/final31 src/final31.cpp 2>&1|head -5; ls bin/final31 2>/dev/null || echo NOBIN", timeout=900)
print(o)
# 24 cases byte-exact
rc, o, e = run(c, f"cd {R} && for f in cases/*.in; do n=$(basename $f .in); ./bin/final31 < $f > /tmp/fo.txt 2>/dev/null; cmp -s /tmp/fo.txt cases/$n.out && echo OK $n || echo BAD $n; done", timeout=1800)
lines = o.splitlines()
bad = [l for l in lines if l.startswith("BAD")]
print("AC:", len([l for l in lines if l.startswith("OK")]), "/24", "bad:", bad)
# pipe mode
rc, o, e = run(c, f"cd {R} && for n in small_00 max_max_01 large_small_00 example_00; do cat cases/$n.in | ./bin/final31 > /tmp/fp.txt 2>/dev/null; cmp -s /tmp/fp.txt cases/$n.out && echo PIPE_OK $n || echo PIPE_BAD $n; done", timeout=1800)
print(o)
c.close()
