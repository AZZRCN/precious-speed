import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()
for name, a, b in [("basic", 4600, 4725), ("newton", 5435, 5530), ("absdivrem", 6239, 6360)]:
    cmd = "cd %s && sed -n '%d,%dp' src/DIV_DEC_orig.cpp" % (R, a, b)
    rc, o, e = run(c, cmd, timeout=600, quiet=True)
    open(rf"E:\lc_boost\work\dv_{name}.txt", "w", encoding="utf-8", errors="replace").write(o)
    print(name, len(o))
c.close()
