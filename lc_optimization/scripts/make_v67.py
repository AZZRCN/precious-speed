import os
W = r"E:\lc_boost\work"

v5 = open(os.path.join(W, "addhex_v5.cpp"), encoding="utf-8").read()
v7 = v5.replace("    if (la <= 16 && lb <= 16) {", "    if (false) {")
assert v7 != v5
open(os.path.join(W, "addhex_v7.cpp"), "w", encoding="utf-8").write(v7)

v3 = open(os.path.join(W, "addhex_v3.cpp"), encoding="utf-8").read()
old = """    __m128i gt9 = _mm_cmpgt_epi8(nib, _mm_set1_epi8(9));
    __m128i asc = _mm_add_epi8(nib, _mm_set1_epi8('0'));
    __m128i alp = _mm_add_epi8(nib, _mm_set1_epi8('A' - 10));
    _mm_storeu_si128((__m128i*)out, _mm_or_si128(_mm_andnot_si128(gt9, asc), _mm_and_si128(gt9, alp)));"""
new = """    _mm_storeu_si128((__m128i*)out, _mm_shuffle_epi8(_mm_load_si128((const __m128i*)HEXCH), nib));"""
assert old in v3
v6 = v3.replace(old, new)
hexch = """alignas(32) static constexpr char HEXCH[32] = {
    '0','1','2','3','4','5','6','7','8','9','A','B','C','D','E','F',
    '0','1','2','3','4','5','6','7','8','9','A','B','C','D','E','F'};
"""
v6 = v6.replace("struct MaskTab {", hexch + "\nstruct MaskTab {")
open(os.path.join(W, "addhex_v6.cpp"), "w", encoding="utf-8").write(v6)
print("ok")
