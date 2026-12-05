import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect()
print(run(c, "ls /home/azzr/gccg | head -20; echo ---; ls /home/azzr/gccg/build/gcc/xg++ 2>/dev/null || echo NO_BUILD; du -sh /home/azzr/gccg 2>/dev/null", timeout=300)[1])
c.close()
