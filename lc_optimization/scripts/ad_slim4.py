import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print(sh(f"cd {R} && grep -n 'istream\\|ostream\\|std::cout\\|std::cerr\\|std::cin' src/v12b.cpp"))
print("=== string/iosfwd users ===")
print(sh(f"cd {R} && grep -n 'toString\\|fromString\\|operator std::string' src/v12b.cpp"))
c.close()
