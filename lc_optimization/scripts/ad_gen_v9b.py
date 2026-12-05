# -*- coding: utf-8 -*-
"""v9b: 3 independent 64-bit divisions (top group derived from c, one fewer mulx)."""
src = open(r"E:\lc_boost\work\adddec_v9.cpp", encoding="latin-1").read()
old = """        const uint64_t e = uv / 10000000000000000ULL;        // uv / 1e16"""
assert old in src
src = src.replace(old, """        const uint64_t e = c / 10000ULL;                     // top group from c""")
open(r"E:\lc_boost\work\adddec_v9b.cpp", "w", encoding="latin-1").write(src)
print("v9b written")
