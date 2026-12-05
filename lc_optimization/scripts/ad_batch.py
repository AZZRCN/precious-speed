"""Batch build for ADD_DEC variants: upload, compile, AC(small subset), no perf."""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
files = sys.argv[1:]


def sh(c, cmd, timeout=1800):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


c = connect()
run(c, "pkill -9 -f 'bin/adv' ; true", quiet=True)
for f in files:
    name, local = f.split("=", 1)
    sftp = c.open_sftp(); sftp.put(local, f"{R}/src/{name}.cpp"); sftp.close()
    o = sh(c, f"cd {R} && rm -f bin/{name}; g++ {F} -o bin/{name} src/{name}.cpp 2>&1|head -8; ls bin/{name} 2>/dev/null || echo NOBIN")
    if "NOBIN" in o:
        print(name, "BUILD FAIL", o[:600]); continue
    o = sh(c, f"cd {R} && for f in cases_ad/*.in; do n=$(basename $f .in); ./bin/{name} < $f > /tmp/ad_$n.txt 2>/dev/null; cmp -s /tmp/ad_$n.txt cases_ad/$n.out || echo BAD $n; done")
    bad = [l.split()[1] for l in o.splitlines() if l.startswith("BAD")]
    print(f"{name:10s} built, bad={bad}", flush=True)
c.close()

