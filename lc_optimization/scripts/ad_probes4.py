"""Break down the 55 cyc/case scan+loop: probes over the 'pscan' base."""
import re

base = open(r"E:\lc_boost\work\adddec_probe_scan.cpp", encoding="latin-1").read()  # scan + fake parse + decDigits + advance


def find_main(src):
    return src


# p1: no decDigits
p1 = base.replace("        uint32_t d = (uv == 0) ? 1u : decDigits(uv);\n        oCursor += d + neg + 1;",
                  "        uint32_t d = 10;\n        oCursor += d + neg + 1;")
assert p1 != base
open(r"E:\lc_boost\work\adddec_probe_p1.cpp", "w", encoding="latin-1").write(p1)

# p2: no sign handling (nega/negb forced 0)
old2 = """        int nega = (p[0] == '-');
        int negb = (p[isp + 1] == '-');"""
assert old2 in base
p2 = base.replace(old2, """        int nega = 0;
        int negb = 0;""")
open(r"E:\lc_boost\work\adddec_probe_p2.cpp", "w", encoding="latin-1").write(p2)

# p3: no prefetch
p3 = base.replace("        __builtin_prefetch(p + 1024, 0, 0);\n", "")
assert p3 != base
open(r"E:\lc_boost\work\adddec_probe_p3.cpp", "w", encoding="latin-1").write(p3)

# p4: only the length math (drop the two range checks' second compare? keep) ->
#     probe the loop-control cost: advance p by a constant instead of inl+1
old4 = """            p += inl + 1;
            writeI64Fast(va + vb);"""
if old4 not in base:
    # pscan uses the nofmt writeI64Fast(val) signature
    old4 = """            iCursor = p + inl + 1;
            writeI64Fast(va + vb);"""
assert old4 in base, "p4 anchor"
p4 = base.replace(old4, """            p += 20;
            writeI64Fast(va + vb);""")
open(r"E:\lc_boost\work\adddec_probe_p4.cpp", "w", encoding="latin-1").write(p4)
print("probes p1..p4 written")
