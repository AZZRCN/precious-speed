import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"   # 判题机是 -std=c++23 -march=native，等价
sftp=c.open_sftp()
for n in (1,2,4):
    sftp.put(rf"E:\lc_boost\deliver\PROBE_t{n}.cpp", f"{R}/src/PROBE_t{n}.cpp")
sftp.close()
for n in (1,2,4):
    rc,o,e = run(c, f"cd {R} && g++ {F} -o bin/PROBE_t{n} src/PROBE_t{n}.cpp 2>&1 | head -5; ls bin/PROBE_t{n} 2>/dev/null || echo NOBIN", timeout=600)
    if "NOBIN" in o: print(f"t{n} BUILD FAIL:", o[:300])
print("--- 墙钟（VM 无并行吞吐，预期 t2≈t1）---")
for n in (1,2,4):
    rc,o,e = run(c, f"cd {R} && /usr/bin/time -f '%e s wall  %U user  %S sys' ./bin/PROBE_t{n} 2>&1 | tail -2", timeout=600)
    print(f"t{n}: {o.strip().splitlines()[-1]}")
c.close()
