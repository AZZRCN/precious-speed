import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print(sh(f"cd {R} && grep -n 'operator+=(const Integer\\|void fromCharRange\\|size_t writeTo\\|static void absSub\\|static void absAdd\\|static int absCompare' src/slim2.cpp | head -20"))
print(sh(f"cd {R} && sed -n '1810,1830p' src/slim2.cpp"))
c.close()
