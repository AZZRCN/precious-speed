import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print(sh(f"cd {R} && grep -n 'fib1\\|fib2\\|^[A-Za-z].*(' src/slim.cpp | sed -n '1,40p'"))
print("=== non-static functions in binary (T) ===")
print(sh(f"cd {R} && nm -C --defined-only bin/slim | grep ' T ' | head -30"))
c.close()
