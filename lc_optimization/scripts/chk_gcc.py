import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect()
print("xg++:", run(c, "ls /home/azzr/gcc-work/build/gcc/xg++ 2>/dev/null || echo MISSING", timeout=120)[1].strip())
print("gcc-work:", run(c, "ls -d /home/azzr/gcc-work 2>/dev/null || echo MISSING", timeout=120)[1].strip())
print("gcc src:", run(c, "ls -d /home/azzr/gcc* /opt/gcc* 2>/dev/null | head -5 || echo NONE", timeout=120)[1].strip())
c.close()
