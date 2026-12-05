import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && readelf --debug-dump=frames bin/slim4 2>&1 | head -60", timeout=900, quiet=True)
print(o)
rc, o2, e2 = run(c, "cd " + R + " && objdump -s -j .data.rel.ro bin/slim4 2>/dev/null | head -10; readelf -SW bin/slim4 | grep -E 'data.rel|got'", timeout=900, quiet=True)
print(o2)
c.close()
