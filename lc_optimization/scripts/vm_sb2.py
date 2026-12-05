import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
sftp=c.open_sftp(); sftp.put(r"E:\lc_boost\work\scanbench.cpp", f"{R}/src/scanbench.cpp"); sftp.close()
run(c, f"cd {R} && g++ -O2 -std=gnu++23 -o bin/scanbench src/scanbench.cpp 2>&1 | head -4", timeout=300)
for which in ["0","1"]:
    best=None
    for i in range(3):
        rc,o,e = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles -x, -- ./bin/scanbench cases_ad/small_00.in {which}", timeout=300)
        m=re.search(r"(\d+),,cycles", e)
        if m: best=min(best or 10**18, int(m.group(1)))
    print(("A(existing digitMask)" if which=="0" else "B(line window)"), f"cycles={best:,d}")
c.close()
