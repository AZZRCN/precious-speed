import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
rc, o, e = run(c, "cd /home/azzr/lc && sed -n '90,130p' src/orig_addhex.cpp", quiet=True)
print(o)
c.close()
