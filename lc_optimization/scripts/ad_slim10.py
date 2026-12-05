import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print("=== remaining global ctor ===")
print(sh(f"cd {R} && nm -C bin/slim2 | grep _GLOBAL__sub_I; readelf -x .init_array bin/slim2 2>/dev/null | head -8"))
print("=== fft/div symbols still emitted ===")
print(sh(f"cd {R} && nm -C bin/slim2 | grep -c 'fft\\|absDiv\\|divRem'; nm -C bin/slim2 | grep 'fft' | head -5"))
print("=== all defined non-weak functions ===")
print(sh(f"cd {R} && nm -C --defined-only bin/slim2 | grep -E ' [TtWw] ' | head -40"))
print("=== throws left in source ===")
print(sh(f"cd {R} && grep -c 'throw' src/slim2.cpp; grep -n 'throw' src/slim2.cpp | head"))
c.close()
