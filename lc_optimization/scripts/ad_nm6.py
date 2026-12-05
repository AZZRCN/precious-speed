import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
rc, o, e = run(c, "cd " + R + " && echo '--- v6 ---'; nm -C bin/v6 | grep -E 'writeI64Fast|decParse|adEmitOne|emitLong'; echo '--- v5 ---'; nm -C bin/v5final | grep -E 'writeI64Fast|decParse|adEmitOne|adSlowLine'", timeout=600, quiet=True)
print(o)
c.close()
