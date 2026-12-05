import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print("=== AlignedAlloc32 ===")
print(sh(f"cd {R} && grep -n 'AlignedAlloc32' -A 20 src/v12b.cpp | head -40"))
print("=== throw statements ===")
print(sh(f"cd {R} && grep -n 'throw ' src/v12b.cpp | head -20"))
print("=== thread_local context ===")
print(sh(f"cd {R} && grep -n 'thread_local' src/v12b.cpp | head -20"))
print("=== std::vector lines ===")
print(sh(f"cd {R} && grep -n 'std::vector' src/v12b.cpp"))
c.close()
