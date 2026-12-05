import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
print(run(c, f"cd {R} && ./bin/addhex_v11 < cases/example_00.in > /tmp/o.txt; cmp -l /tmp/o.txt cases/example_00.out | head -5; echo ---; tail -c 120 /tmp/o.txt; echo; echo ---; tail -c 120 cases/example_00.out | od -c | head -6")[1])
c.close()
