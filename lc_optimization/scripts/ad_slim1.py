import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print("=== std:: symbols in v4final ===")
print(sh(f"cd {R} && nm -C bin/v4final | grep 'std::' | head -40"))
print("=== global ctors ===")
print(sh(f"cd {R} && nm -C bin/v4final | grep '_GLOBAL__sub_I'"))
print("=== biggest functions ===")
print(sh(f"cd {R} && nm -C --size-sort -S bin/v4final | tail -15"))
print("=== source: iostream/string/complex/vector usage ===")
print(sh(f"cd {R} && grep -n 'iostream\\|std::string\\|std::complex\\|std::vector\\|std::cout\\|std::cerr' src/v12b.cpp | head -40"))
c.close()
