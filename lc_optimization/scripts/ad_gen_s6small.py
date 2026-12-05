"""Timing probe: shrink the 4-digit table footprint to 4KB (wrong output) to measure
how much the 40KB table's L1 misses cost."""
base = open(r"E:\lc_boost\work\adddec_slim6.cpp", encoding="latin-1").read()
old = """        std::memcpy(op + 0,  &hint::outTable.t[q2], 4);
        std::memcpy(op + 4,  &hint::outTable.t[g3], 4);
        std::memcpy(op + 8,  &hint::outTable.t[g2], 4);
        std::memcpy(op + 12, &hint::outTable.t[g1], 4);
        std::memcpy(op + 16, &hint::outTable.t[g0], 4);"""
if old not in base:
    old = """        std::memcpy(sc + 0,  &hint::outTable.t[q2], 4);
        std::memcpy(sc + 4,  &hint::outTable.t[g3], 4);
        std::memcpy(sc + 8,  &hint::outTable.t[g2], 4);
        std::memcpy(sc + 12, &hint::outTable.t[g1], 4);
        std::memcpy(sc + 16, &hint::outTable.t[g0], 4);"""
assert old in base, "table stores anchor"
new = old
for g in ["q2", "g3", "g2", "g1", "g0"]:
    new = new.replace("t[%s]" % g, "t[%s & 1023]" % g)
v = base.replace(old, new)
open(r"E:\lc_boost\work\adddec_s6small.cpp", "w", encoding="latin-1").write(v)
print("s6small written")
