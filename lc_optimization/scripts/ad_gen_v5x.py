"""v5 micro-variants: prefetch distance and scalar sign detection."""
base = open(r"E:\lc_boost\work\adddec_slim6.cpp", encoding="latin-1").read()

# A: prefetch 512 / 2048
for d in (512, 2048):
    v = base.replace("__builtin_prefetch(p + 1024, 0, 0);", "__builtin_prefetch(p + %d, 0, 0);" % d)
    assert v != base
    open(r"E:\lc_boost\work\adddec_s6pf%d.cpp" % d, "w", encoding="latin-1").write(v)

# B: sign from cmpb instead of the 64B '-' mask
old_sig = """        uint32_t g0 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v0, VNEG)));
        uint32_t g1 = uint32_t(_mm256_movemask_epi8(_mm256_cmpeq_epi8(v1, VNEG)));"""
assert old_sig in base
v = base.replace(old_sig, """        uint32_t g0 = 0, g1 = 0;""")
# adEmitOne: replace mask-derived signs with cmpb
old_sign = """        int nega = int(mneg & 1u);
        int negb = int((mneg >> (isp + 1)) & 1u);"""
assert old_sign in v
v = v.replace(old_sign, """        int nega = (p[0] == '-');
        int negb = (p[isp + 1] == '-');""")
v = v.replace("uint32_t(mn), op, a, b)", "uint32_t(mn), op, a, b)")
open(r"E:\lc_boost\work\adddec_s6sign.cpp", "w", encoding="latin-1").write(v)
print("variants written")
