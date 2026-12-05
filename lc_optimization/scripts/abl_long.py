import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

c = connect()
put(c, r"E:\lc_boost\work\split_long.py", "/home/azzr/lc/src/split_long.py")
run(c, "cd /home/azzr/lc && python3 src/split_long.py")
for b in ["v26", "v31"]:
    for f in ["long32", "short32"]:
        rc, o, e = run(c, "cd /home/azzr/lc && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/%s < /tmp/%s.in > /dev/null" % (b, f), timeout=600)
        print(b, f, o.replace("\n", " ").strip())
c.close()
