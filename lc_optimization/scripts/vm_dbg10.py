import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
print(run(c, f"cd {R} && ./bin/addhex_v10 < cases/small_00.in > /tmp/o.txt; echo RC=$?; ls -l /tmp/o.txt cases/small_00.out")[1])
print(run(c, f"cd {R} && cmp /tmp/o.txt cases/small_00.out && echo SAME || echo DIFF")[1])
print(run(c, f"cd {R} && ldd bin/addhex_v10 2>&1 | head -5")[1])
c.close()
