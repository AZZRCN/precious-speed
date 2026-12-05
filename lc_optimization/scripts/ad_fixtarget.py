# -*- coding: utf-8 -*-
"""Regenerate the long-path input with LF endings, verify the target, then run CORGE."""
import random
import sys

sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

# 1) LF-only inputs (binary write)
random.seed(11)
cases = []
for La, Lb, nlines in [(1000, 1000, 5), (50000, 50000, 3), (2000000, 2000000, 1)]:
    lines = [str(nlines)]
    for _ in range(nlines):
        a = "".join(random.choice("0123456789") for _ in range(random.randint(La // 2, La))).lstrip("0") or "1"
        b = "".join(random.choice("0123456789") for _ in range(random.randint(Lb // 2, Lb))).lstrip("0") or "1"
        if random.random() < 0.5:
            a = "-" + a
        if random.random() < 0.5:
            b = "-" + b
        lines.append(a + " " + b)
    cases.append((f"{La}x{nlines}", ("\n".join(lines) + "\n").encode()))

for name, blob in cases:
    open(rf"E:\lc_boost\work\lp_{name}.in", "wb").write(blob)
    print(name, len(blob), "bytes")

c = connect()
R = "/home/azzr/lc"
put(c, r"E:\lc_boost\work\longpath_target.cpp", f"{R}/src/lp_target.cpp")
# small rep for CORGE + big ones for correctness
put(c, r"E:\lc_boost\work\lp_1000x5.in", f"{R}/lp_target.in")
put(c, r"E:\lc_boost\work\lp_50000x3.in", f"{R}/lp_big1.in")
put(c, r"E:\lc_boost\work\lp_2000000x1.in", f"{R}/lp_big2.in")
F = "-O2 -std=gnu++23 -march=znver3"
print(run(c, f"cd {R} && g++ {F} -o bin/lp_t src/lp_target.cpp 2>&1|head -3; ls bin/lp_t", timeout=900)[1])

for tag, inp in [("1000x5", "lp_target.in"), ("50000x3", "lp_big1.in"), ("2Mx1", "lp_big2.in")]:
    rc, o, e = run(c, f"cd {R} && ./bin/lp_t < {inp} > /tmp/lp_{tag}.out 2>/tmp/lp_{tag}.err; echo rc=$?; wc -c < /tmp/lp_{tag}.out; head -3 /tmp/lp_{tag}.err", timeout=1800, quiet=True)
    print(tag, o.replace("\n", " "))

# python oracle comparison
cmd = ("cd " + R + " && python3 - <<'EOF'\n"
       "import sys\n"
       "sys.set_int_max_str_digits(0)\n"
       "ok=True\n"
       "for tag, f in [('1000x5','lp_target.in'),('50000x3','lp_big1.in'),('2Mx1','lp_big2.in')]:\n"
       "    lines=open(f).read().split('\\n')\n"
       "    T=int(lines[0]); exp=[str(int(a)+int(b)) for a,b in (l.split() for l in lines[1:1+T])]\n"
       "    got=open('/tmp/lp_%s.out'%tag).read().split('\\n')[:T]\n"
       "    bad=sum(1 for i in range(T) if got[i]!=exp[i])\n"
       "    print(tag, 'AC' if bad==0 else 'BAD %d'%bad, T)\n"
       "EOF")
rc, o, e = run(c, cmd, timeout=1800, quiet=True)
print(o)
c.close()
