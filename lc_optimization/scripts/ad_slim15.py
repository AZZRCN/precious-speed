import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print(sh(f"cd {R} && objdump --dwarf=frames bin/slim3 2>/dev/null | grep -i -B6 'lsda' | head -40"))
print("=== except table raw ===")
print(sh(f"cd {R} && objdump -s -j .gcc_except_table bin/slim3"))
c.close()
