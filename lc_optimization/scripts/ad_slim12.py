import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


o = sh(f"cd {R} && readelf --debug-dump=frames bin/slim2 2>/dev/null | grep -B2 -A1 'LSDA' | head -30")
print(o)
print("=== symbol table around the LSDA-referencing FDE ===")
print(sh(f"cd {R} && nm -n --defined-only bin/slim2 | head -40"))
c.close()
