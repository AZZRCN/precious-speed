"""Probes on v5 (slim6): isolate format cost."""
base = open(r"E:\lc_boost\work\adddec_slim6.cpp", encoding="latin-1").read()
start = base.index("    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {")
end = base.index("    // one case: signs from the pre-computed '-' mask")
probe = """    __attribute__((always_inline)) static inline void writeI64Fast(int64_t val, char *&op) {
        uint64_t neg = uint64_t(val < 0);
        uint64_t m = uint64_t(-int64_t(neg));
        uint64_t uv = (uint64_t(val) ^ m) - m;
        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        op += d + neg + 1;
    }

"""
open(r"E:\lc_boost\work\adddec_s6nofmt.cpp", "w", encoding="latin-1").write(base[:start] + probe + base[end:])
print("probe written")
