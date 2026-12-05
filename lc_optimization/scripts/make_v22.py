import sys
src = open(r"E:\lc_boost\work\addhex_v21.cpp", encoding="utf-8").read()
src = src.replace("        __builtin_prefetch(p + PF_DIST, 0, 0);",
"        __builtin_prefetch(p + PF_DIST, 0, 0);\n#ifdef PF_W\n        __builtin_prefetch(out + PF_W, 1, 0);\n#endif")
open(r"E:\lc_boost\work\addhex_v22.cpp","w",encoding="utf-8").write(src)
print("v22 written")
