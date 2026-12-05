import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


print("=== undefined libstdc++ symbols ===")
print(sh(f"cd {R} && nm -u bin/v4final | grep -E 'GLIBCXX|_Znwm|_ZdlPv|__cxa' "))
print("=== count std::vector occurrences in source ===")
print(sh(f"cd {R} && grep -c 'std::vector' src/v12b.cpp"))
print("=== vector methods used ===")
print(sh(f"cd {R} && grep -oE '\\.(size|resize|data|begin|end|push_back|pop_back|clear|capacity|reserve|back|front|swap|assign|insert|erase|empty)\\(' src/v12b.cpp | sort | uniq -c | sort -rn"))
print("=== iostream / cout uses ===")
print(sh(f"cd {R} && grep -n 'std::cout\\|std::cerr\\|std::cin\\|#include <iostream>' src/v12b.cpp"))
print("=== DataVec usage ===")
print(sh(f"cd {R} && grep -n 'DataVec\\|data\\.' src/v12b.cpp | head -50"))
c.close()
