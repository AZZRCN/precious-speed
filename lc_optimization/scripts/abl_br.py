import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
for f in ["d16", "d1718"]:
    rc, o, e = run(c, "cd /home/azzr/lc && taskset -c 0 perf stat -e cycles,instructions,branch-misses,branches -x, -- ./bin/v32 < /tmp/%s.in > /dev/null" % f, timeout=600)
    print(f, o.replace("\n", " ").strip())
c.close()
