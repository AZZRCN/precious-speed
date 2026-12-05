import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
F = "-O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
c = connect()
src = open(r"E:\lc_boost\work\adddec_v6.cpp", encoding="latin-1").read()
old = """        int na = parseLimbs(as, la, LA);
        int nb = parseLimbs(bs, lb, LB);"""
assert old in src
src = src.replace(old, old + """
        std::fprintf(stderr, "DBG isp=%d inl=%d nega=%d negb=%d la=%d lb=%d na=%d nb=%d A0=%u B0=%u\\n",
                     isp, inl, nega, negb, la, lb, na, nb, LA[0], LB[0]);""")
src = src.replace("#include <cstdint>", "#include <cstdint>\n#include <cstdio>")
open(r"E:\lc_boost\work\adddec_v6dbg.cpp", "w", encoding="latin-1").write(src)
put(c, r"E:\lc_boost\work\adddec_v6dbg.cpp", f"{R}/src/v6dbg.cpp")
run(c, f"cd {R} && rm -f bin/v6dbg; g++ {F} -o bin/v6dbg src/v6dbg.cpp 2>&1|head -5", timeout=900)
rc, o, e = run(c, f"cd {R} && printf '3\\n-123456789012345678901234567890 1\\n1 2\\n-100000000000000000000 99999999999999999999\\n' | ./bin/v6dbg; echo ---; printf '3\\n-123456789012345678901234567890 1\\n1 2\\n-100000000000000000000 99999999999999999999\\n' | ./bin/v5final", timeout=600)
print(o)
print(e)
c.close()
