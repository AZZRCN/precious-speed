import sys
src = open(r"E:\lc_boost\work\addhex_v26.cpp", encoding="utf-8").read()
n0 = src.count("MADV_HUGEPAGE")
src = src.replace("madvise(inbuf_, sizeof(inbuf_), MADV_HUGEPAGE);", "madvise(inbuf_, sizeof(inbuf_), MADV_NOHUGEPAGE);")
src = src.replace("madvise(outbuf_, sizeof(outbuf_), MADV_HUGEPAGE);", "madvise(outbuf_, sizeof(outbuf_), MADV_NOHUGEPAGE);")
src = src.replace("alignas(1 << 21) static char inbuf_", "alignas(64) static char inbuf_")
src = src.replace("alignas(1 << 21) static char outbuf_", "alignas(64) static char outbuf_")
assert "MADV_HUGEPAGE" not in src, "still has MADV_HUGEPAGE"
open(r"E:\lc_boost\work\addhex_v29.cpp","w",encoding="utf-8").write(src)
print("v29 written; replaced HUGEPAGE occurrences:", n0)
