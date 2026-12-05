"""Timing probe: 16B copy instead of 32B (wrong for long outputs, timing only)."""
base = open(r"E:\lc_boost\work\adddec_slim6.cpp", encoding="latin-1").read()
old = "        std::memcpy(op, sc + 20 - d - neg, 32);"
assert old in base
open(r"E:\lc_boost\work\adddec_s6cp16.cpp", "w", encoding="latin-1").write(base.replace(old, "        std::memcpy(op, sc + 20 - d - neg, 16);"))
print("s6cp16 written")
