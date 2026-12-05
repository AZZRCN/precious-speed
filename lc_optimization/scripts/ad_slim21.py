import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && sed -n '255,300p' /tmp/fr.txt", timeout=900, quiet=True)
print(o)
c.close()
