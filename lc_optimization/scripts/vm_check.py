import sys, os
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect(); R = "/home/azzr/lc"
name = sys.argv[1]
sftp = c.open_sftp()
sftp.put(rf"E:\lc_boost\work\{name}.cpp", f"{R}/src/{name}.cpp")
sftp.close()
rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/{name} src/{name}.cpp 2>&1 | head -8; echo BUILD_RC=$?")
print(out.strip())
bad = []
for case in ["example_00", "small_00", "medium_00", "large_small_00", "max_max_00", "carry_chain_01", "power_00", "sum_zero_00"]:
    rc, out, err = run(c, f"cd {R} && ./bin/{name} < cases/{case}.in > /tmp/o.txt 2>/tmp/e.txt; echo RC=$?")
    rcode = out.strip().splitlines()[-1]
    rc2, out2, err2 = run(c, f"cd {R} && cmp /tmp/o.txt cases/{case}.out && echo SAME || echo DIFF")
    st = out2.strip()
    print(f"  {case:16s} {rcode:8s} {st}")
    if st != "SAME":
        bad.append(case)
print("BAD:", bad)
c.close()
