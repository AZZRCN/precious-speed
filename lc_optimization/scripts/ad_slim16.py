import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print(sh(f"cd {R} && grep -n 'static void absSub\\|static void absAdd\\|static int absCompare\\|static bool absSub\\|absSub(\\|absAdd(\\|absCompare(' src/slim3.cpp | head -20"))
print(sh(f"cd {R} && nm -C bin/slim3 | grep -i cold"))
print(sh(f"cd {R} && sed -n '1548,1560p;1600,1615p' src/slim3.cpp"))
c.close()
