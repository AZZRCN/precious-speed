# -*- coding: utf-8 -*-
"""Patch the long-path target with a limb-range assert and print per-line sizes."""
import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

p = r"E:\lc_boost\work\longpath_target.cpp"
s = open(p, encoding="latin-1").read()
s = s.replace("#include <cstdio>", "#include <cstdio>\n#include <cstdlib>", 1)
old = """        uint32_t top = r[n - 1];"""
assert old in s
s = s.replace(old, """        uint32_t top = r[n - 1];
        if (top >= 10000u) { std::fprintf(stderr, "BAD top=%u n=%d\\n", top, n); std::abort(); }""", 1)
old2 = """            std::memcpy(op, &outTable.t[r[i]], 4);"""
assert old2 in s
s = s.replace(old2, """            if (r[i] >= 10000u) { std::fprintf(stderr, "BAD limb=%u i=%d n=%d\\n", r[i], i, n); std::abort(); }
            std::memcpy(op, &outTable.t[r[i]], 4);""", 1)
# per-line debug
old3 = """        int nr, sign;"""
assert old3 in s
s = s.replace(old3, """        int nr, sign;
        std::fprintf(stderr, "LINE isp=%d inl=%d nega=%d negb=%d na=%d nb=%d\\n", isp, inl, nega, negb, na, nb);""", 1)
open(p, "w", encoding="latin-1").write(s)
print("patched")

R = "/home/azzr/lc"
c = connect()
put(c, p, f"{R}/src/lp_target.cpp")
put(c, r"E:\lc_boost\work\longpath_target.in", f"{R}/lp_target.in")
rc, o, e = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -march=znver3 -o bin/lp_dbg src/lp_target.cpp 2>&1|head -5 && ./bin/lp_dbg < lp_target.in > /tmp/dbg.out 2>/tmp/dbg.err; echo rc=$?; head -8 /tmp/dbg.err; wc -c < /tmp/dbg.out", timeout=900, quiet=True)
print(o)
c.close()
