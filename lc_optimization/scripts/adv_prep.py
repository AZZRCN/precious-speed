import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
# rebuild bin/v31 from the exact delivered source
sftp = c.open_sftp()
sftp.put(r"E:\lc_boost\deliver\ADD_HEX_v31.cpp", f"{R}/src/v31_submitted.cpp")
sftp.close()
run(c, f"cd {R} && g++ {F} -o bin/v31 src/v31_submitted.cpp 2>&1|head -5; ls -la bin/v31")
put(c, r"E:\lc_boost\work\adv_gen.py", f"{R}/src/adv_gen.py")
put(c, r"E:\lc_boost\work\adv_run.py", f"{R}/src/adv_run.py")
run(c, f"cd {R} && rm -rf /tmp/adv && python3 src/adv_gen.py")
c.close()
