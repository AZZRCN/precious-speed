"""Probe: scan only (parse replaced by constants)."""
base = open(r"E:\lc_boost\work\adddec_pf1024.cpp", encoding="latin-1").read()

# nofmt base (format reduced to a cursor advance)
start = base.index("    // '-' + decimal + '\\n' straight into the output cursor;")
end = base.index("    // long / >18-digit line: original token scanning + Integer path")
nofmt = """    static inline void writeI64Fast(int64_t val) {
        uint64_t neg = uint64_t(val < 0);
        uint64_t m = uint64_t(-int64_t(neg));
        uint64_t uv = (uint64_t(val) ^ m) - m;
        uint32_t d = (uv == 0) ? 1u : decDigits(uv);
        oCursor += d + neg + 1;
    }

"""

src = base[:start] + nofmt + base[end:]
# scan only: replace the two decParse calls with constants
old = """            uint64_t pa = (diga <= 16) ? decParse16(p + isp, diga) : decParse18(p + isp, diga);
            uint64_t pb = (digb <= 16) ? decParse16(p + inl, digb) : decParse18(p + inl, digb);"""
assert old in src
src2 = src.replace(old, """            uint64_t pa = uint64_t(diga) * 7;
            uint64_t pb = uint64_t(digb) * 3;""")
open(r"E:\lc_boost\work\adddec_probe_scan.cpp", "w", encoding="latin-1").write(src2)

# parse only (no scan): inl/isp forced, but must keep iCursor advancing consistently:
# simplest: keep the real scan but skip the format (nofmt) -> already have. Skip.
open(r"E:\lc_boost\work\adddec_probe_nofmt2.cpp", "w", encoding="latin-1").write(src)
print("scan probe written")
