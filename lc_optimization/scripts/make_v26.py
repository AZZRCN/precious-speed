import sys
src = open(r"E:\lc_boost\work\addhex_v25.cpp", encoding="utf-8").read()
old = "void* m = mmap(res + pg, n, PROT_READ, MAP_PRIVATE | MAP_FIXED, 0, 0);"
if old not in src:
    old = "            void* m = mmap(res + pg, n, PROT_READ, MAP_PRIVATE | MAP_FIXED, 0, 0);"
    new = "            void* m = mmap(res + pg, n, PROT_READ, MAP_PRIVATE | MAP_FIXED | MAP_POPULATE, 0, 0);"
else:
    new = "void* m = mmap(res + pg, n, PROT_READ, MAP_PRIVATE | MAP_FIXED | MAP_POPULATE, 0, 0);"
assert old in src
src = src.replace(old, new)
open(r"E:\lc_boost\work\addhex_v26.cpp","w",encoding="utf-8").write(src)
print("v26 written")
