import re
src = open(r"E:\lc_boost\work\addhex_v3.cpp", encoding="utf-8").read()

# ---- region markers ----
parse_start = "                __m256i wa = _mm256_loadu_si256((const __m256i*)(p + isp - 32));"
parse_end = "                uint64_t bl = __builtin_bswap64((uint64_t)_mm_cvtsi128_si64(_mm256_extracti128_si256(pkb, 1)));"
i0 = src.index(parse_start); i1 = src.index(parse_end) + len(parse_end)
parse_region = src[i0:i1]

add_start = "                uint64_t rh, rl;"
add_end = "                }\n\n                int bh_ = rh"
j0 = src.index(add_start); j1 = src.index(add_end)
add_region = src[j0:j1]

fmt_start = "                int bh_ = rh ? 64 - (int)_lzcnt_u64(rh) : 0;"
fmt_end = "                p += inl + 1;"
k0 = src.index(fmt_start); k1 = src.index(fmt_end)
fmt_region = src[k0:k1]

def make(abl):
    s = src
    if abl >= 2:  # kill parse
        s = s[:i0] + "                uint64_t ah=0,al=(uint64_t)la,bh=0,bl=(uint64_t)lb;\n" + s[i1:]
    if abl >= 3:  # kill add
        s = s[:j0] + "                uint64_t rh = ah, rl = al; int sign = 0;\n" + s[j1:]
    if abl >= 1:  # kill format
        s = s[:k0] + "                out += d_hack();\n" + s[k1:]
    return s

base = open(r"E:\lc_boost\work\addhex_v3.cpp", encoding="utf-8").read()
for abl in (0, 1, 2, 3):
    s = base
    if abl >= 2:
        s = s.replace(parse_region, "                uint64_t ah=0,al=(uint64_t)la,bh=0,bl=(uint64_t)lb;")
    if abl >= 3:
        # replace entire add block with trivial
        s = s.replace(add_region, "                uint64_t rh = ah, rl = al; int sign = 0;\n")
    if abl >= 1:
        s = s.replace(fmt_region, "                int d = 4; int ndh = 0; int neg = 0;\n")
    open(rf"E:\lc_boost\work\abl{abl}.cpp", "w", encoding="utf-8").write(s)
    print("abl", abl, "ok")
