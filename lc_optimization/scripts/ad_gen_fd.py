"""Finite-difference probes of the 30-cycle format: add one segment at a time.
All probes advance the cursor (loop stays valid), output is intentionally wrong."""
base = open(r"E:\lc_boost\work\adddec_slim6.cpp", encoding="latin-1").read()
start = base.index("    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {")
end = base.index("    // one case: signs from the pre-computed '-' mask")

COMMON = """        uint64_t neg = uint64_t(val < 0);
        uint64_t m = uint64_t(-int64_t(neg));
        uint64_t uv = (uint64_t(val) ^ m) - m;
"""

def body(stage):
    s = COMMON
    if stage >= 1:
        s += """        uint64_t q1 = uv / 100000000ULL;
        uint32_t r1 = uint32_t(uv - q1 * 100000000ULL);
        uint32_t q2 = 0, r2 = uint32_t(q1);
        if (__builtin_expect(q1 >= 100000000ULL, 0)) {
            q2 = uint32_t(q1 / 100000000ULL);
            r2 = uint32_t(q1 - uint64_t(q2) * 100000000ULL);
        }
        uint32_t g3 = r2 / 10000u, g2 = r2 - g3 * 10000u;
        uint32_t g1 = r1 / 10000u, g0 = r1 - g1 * 10000u;
"""
    s += "        uint32_t d = (uv == 0) ? 1u : decDigits(uv);\n"
    if stage == 1:
        s += '        __asm__ volatile("" :: "r"(g0), "r"(g1), "r"(g2), "r"(g3), "r"(q2), "r"(d));\n'
    if stage == 2:
        s += """        uint64_t acc = uint64_t(hint::outTable.t[q2]) + hint::outTable.t[g3]
                     + hint::outTable.t[g2] + hint::outTable.t[g1] + hint::outTable.t[g0];
        __asm__ volatile("" :: "r"(acc), "r"(d));
"""
    s += "        op += d + neg + 1;\n"
    return s

for stage in (0, 1, 2):
    fn = "    static inline void writeI64Fast(int64_t val, char *&op) {\n" + body(stage) + "    }\n\n"
    open(r"E:\lc_boost\work\adddec_fd%d.cpp" % stage, "w", encoding="latin-1").write(base[:start] + fn + base[end:])
    print("fd%d written" % stage)
