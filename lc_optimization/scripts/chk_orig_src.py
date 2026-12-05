import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
rc, o, e = run(c, "cd /home/azzr/lc && head -60 src/orig_addhex.cpp", quiet=True)
print(o)
rc, o, e = run(c, "cd /home/azzr/lc && grep -n 'MAX\\|reserve\\|resize\\|cin\\|ios\\|T\\b' src/orig_addhex.cpp | head -40", quiet=True)
print(o)
c.close()
