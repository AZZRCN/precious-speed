import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print(sh(f"cd {R} && grep -n '_hint_export_' src/slim.cpp"))
print("=== fib section end ===")
print(sh(f"cd {R} && sed -n '4085,4100p' src/slim.cpp"))
c.close()
