src = open(r"E:\lc_boost\work\addhex_v25.cpp", encoding="utf-8").read()
# 1) drop MAP_POPULATE (v25 has none by construction) -- ensure
src = src.replace(" | MAP_POPULATE", "")
# 2) output buffer: 4 MiB, 2 MiB aligned, THP (fits 2 complete huge pages)
src = src.replace("alignas(1 << 21) static char outbuf_[OUTCAP + PAD];",
                  "alignas(1 << 21) static char outbuf_[4u << 20];")
open(r"E:\lc_boost\work\addhex_v30.cpp","w",encoding="utf-8").write(src)
print("v30 written; MAP_POPULATE present:", "MAP_POPULATE" in src)
