import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && sed -n '4600,4720p' src/DIV_DEC_orig.cpp", timeout=600, quiet=True)
print(o)
c.close()
