"""v3 candidate A: pad A/B/Rr to whole 2 MiB so each gets a THP (madvise VMA splits at 2MiB)."""
src = open(r"E:\lc_boost\deliver\MUL_HEX_v2.cpp", encoding="utf-8").read()

old = "alignas(HP) static u64 A[MAXC + 8], B[MAXC + 8], Rr[2 * MAXC + 16];"
assert old in src
new = ("// 2 MiB 整块: madvise(MADV_HUGEPAGE) 会按范围切 VMA, 若块尾不在 2 MiB 边界上,\n"
       "// 起点的 2 MiB 页就不完整 -> 退化成 4 KiB 页 (实测每次缺页 ~11k cycles)。\n"
       "alignas(HP) static u64 A[262144], B[262144], Rr[262144];")
src = src.replace(old, new, 1)

open(r"E:\lc_boost\work\v3a.cpp", "w", encoding="utf-8").write(src)
print("wrote v3a.cpp")
