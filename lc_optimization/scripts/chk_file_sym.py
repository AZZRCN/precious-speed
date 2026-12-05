import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
rc, o, e = run(c, "cd /home/azzr/lc && readelf -s bin/v31 2>/dev/null | grep -i FILE; readelf -s bin/final31 2>/dev/null | grep -i FILE", quiet=True)
print(o)
rc, o, e = run(c, "cd /home/azzr/lc && cmpdiff=$(for f in /tmp/adv/g5.in /tmp/adv/g6.in cases/example_00.in cases/small_00.in; do ./bin/v31 < $f > /tmp/a.txt; ./bin/final31 < $f > /tmp/b.txt; cmp -s /tmp/a.txt /tmp/b.txt || echo DIFF:$f; done); echo \"$cmpdiff\"", quiet=True)
print("output-identical check:", o.strip() or "ALL SAME")
c.close()
