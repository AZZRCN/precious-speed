# -*- coding: utf-8 -*-
"""Finite-difference probes of the scan+loop in v7 (wrong output, timing only)."""
src = open(r"E:\lc_boost\work\adddec_v7.cpp", encoding="latin-1").read()
probes = {}

# --- P1: no '-' mask (drop 2 loads + 2 cmpeq + 2 movemask + combine)
a = """        uint32_t g0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNEG)));
        uint32_t g1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNEG)));"""
if a in src:
    probes["v7nneg"] = src.replace(a, "        uint32_t g0 = 0, g1 = 0; (void)VNEG;")

# --- P2: no ' ' mask: derive isp from the newline positions
a = """        uint32_t s0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VSP)));
        uint32_t s1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VSP)));"""
if a in src:
    b = src.replace(a, "        uint32_t s0 = 0, s1 = 0; (void)VSP;")
    # isp1/isp2 from inl1/inl2 ; single-case isp from inl
    b = b.replace("""                int isp1 = int(_tzcnt_u64(sp & lowmask));
                int isp2 = int(_tzcnt_u64(sp & ~lowmask));""",
                  """                int isp1 = inl1 >> 1;
                int isp2 = inl1 + 1 + ((inl2 - inl1 - 1) >> 1);""")
    b = b.replace("""            inl = int(_tzcnt_u32(n0));
            isp = s0 ? int(_tzcnt_u32(s0)) : -1;""",
                  """            inl = int(_tzcnt_u32(n0));
            isp = inl >> 1;""")
    b = b.replace("""            inl = 32 + int(_tzcnt_u32(n1));
            isp = s0 ? int(_tzcnt_u32(s0)) : 32 + int(_tzcnt_u32(s1));""",
                  """            inl = 32 + int(_tzcnt_u32(n1));
            isp = inl >> 1;""")
    probes["v7nsp"] = b

# --- P3: no 2-case batching
a = "        if (__builtin_expect(n0 != 0, 1) && t >= 2) {"
if a in src:
    probes["v7nobatch"] = src.replace(a, "        if (false) {")

# --- P4: no prefetch
a = "        __builtin_prefetch(p + 1024, 0, 0);"
if a in src:
    probes["v7nopf"] = src.replace(a, "")

# --- P5: no newline mask either (fixed line length)
a = """        uint32_t n0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNL)));
        uint32_t n1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNL)));"""
if a in src:
    b = src.replace(a, "        uint32_t n0 = 0, n1 = 0; (void)VNL;")
    b = b.replace("""            inl = int(_tzcnt_u32(n0));
            isp = inl >> 1;""", """            inl = 24;
            isp = 11;""")
    b = b.replace("""        if (__builtin_expect(n0 != 0, 1)) {
            inl = int(_tzcnt_u32(n0));""", """        if (false) {
            inl = 24;""")
    probes["v7nscan"] = b

for name, s in probes.items():
    open(r"E:\lc_boost\work\adddec_%s.cpp" % name, "w", encoding="latin-1").write(s)
    print(name, "written", len(s))
print("count", len(probes))
