import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
# final candidate = pf1024
put(c, r"E:\lc_boost\work\adddec_pf1024.cpp", f"{R}/src/v2.cpp")
run(c, "pkill -9 -f 'bin/v2' ; true", quiet=True)
print(run(c, f"cd {R} && g++ {F} -o bin/v2 src/v2.cpp 2>&1|head -5; ls bin/v2", timeout=900)[1])
put(c, r"E:\lc_boost\work\advd_gen.py", f"{R}/src/advd_gen.py")
put(c, r"E:\lc_boost\work\advd_run.py", f"{R}/src/advd_run.py")
print(run(c, f"cd {R} && rm -rf /tmp/advd && python3 src/advd_gen.py", timeout=900)[1])
c.close()
