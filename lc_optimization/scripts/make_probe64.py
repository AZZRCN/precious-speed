src = open(r"E:\lc_boost\work\addhex_v11.cpp", encoding="utf-8").read()
# probe: force 64-bit path for all <=18 digit cases (timing probe; output wrong for 17/18-digit)
old = "    if (la > 16 || lb > 16) {"
new = "    if (false && (la > 16 || lb > 16)) {"
assert old in src
src2 = src.replace(old, new)
# also widen the guard so it doesn't fall into general
src2 = src2.replace("        if (la > 18 || lb > 18) return emit_general(line, total, out);",
                    "        if (la > 18 || lb > 18) return emit_general(line, total, out);")
open(r"E:\lc_boost\work\probe64.cpp", "w", encoding="utf-8").write(src2)
print("probe written")
