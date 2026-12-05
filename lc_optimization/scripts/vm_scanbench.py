import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\scanbench.cpp", f"{R}/src/scanbench.cpp"); sftp.close()
print(run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/scanbench src/scanbench.cpp 2>&1 | head -6")[1])
print(run(c, f"cd {R} && ./bin/scanbench cases_ad/small_00.in", timeout=300)[1])
for _ in range(2):
    print(run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/scanbench cases_ad/small_00.in", timeout=300)[2])
c.close()
