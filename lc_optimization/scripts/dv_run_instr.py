import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
run(c, "pkill -9 -f 'bin/div_instr' ; true", quiet=True)
print(run(c, f"cd {R} && rm -f bin/div_instr; g++ {F} -o bin/div_instr src/div_instr.cpp 2>&1|head -8; ls bin/div_instr", timeout=1200)[1])
for case in ["r_nearly_zero_01", "r_nearly_zero_00", "burnikel_ziegler_bound_00", "burnikel_ziegler_bound_01"]:
    rc, o, e = run(c, f"cd {R} && ./bin/div_instr < cases_dd/{case}.in > /tmp/di.out 2>/tmp/di.err; cat /tmp/di.err; cmp -s /tmp/di.out cases_dd/{case}.out && echo AC_OK || echo AC_BAD", timeout=1800)
    print(case, ":", e.strip(), "|", o.strip())
c.close()
