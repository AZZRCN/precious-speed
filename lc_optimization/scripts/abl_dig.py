import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

c = connect()
put(c, r"E:\lc_boost\work\split_dig.py", "/home/azzr/lc/src/split_dig.py")
run(c, "cd /home/azzr/lc && python3 src/split_dig.py")
for f in ["d16", "d1718"]:
    for b in ["v32"]:
        rc, o, e = run(c, "cd /home/azzr/lc && taskset -c 0 perf stat -e cycles,instructions -x, -- ./bin/%s < /tmp/%s.in > /dev/null" % (b, f), timeout=600)
        print(f, o.replace("\n", " ").strip())
c.close()
