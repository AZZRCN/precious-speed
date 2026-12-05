import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

c = connect()
put(c, r"E:\lc_boost\work\ad_dist.py", "/home/azzr/lc/src/ad_dist.py")
rc, o, e = run(c, "cd /home/azzr/lc && python3 src/ad_dist.py", timeout=600)
print(o)
c.close()
