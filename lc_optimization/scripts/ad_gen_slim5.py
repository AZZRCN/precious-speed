"""slim5: noexcept on initInput/flushOutput too (main's cleanup pad was the last EH user)."""
base = open(r"E:\lc_boost\work\adddec_slim4.cpp", encoding="latin-1").read()
pairs = [
    ("    void flushOutput() {", "    void flushOutput() noexcept {"),
    ("    static void initInput() {", "    static void initInput() noexcept {"),
]
v = base
for a, b in pairs:
    assert a in v, a
    v = v.replace(a, b)
open(r"E:\lc_boost\work\adddec_slim5.cpp", "w", encoding="latin-1").write(v)
print("slim5 written")
