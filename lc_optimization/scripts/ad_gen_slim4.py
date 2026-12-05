"""slim4: noexcept on all emitted helpers."""
base = open(r"E:\lc_boost\work\adddec_slim3.cpp", encoding="latin-1").read()
pairs = [
    ("        static int absCompare(View input1, View input2)\n",
     "        static int absCompare(View input1, View input2) noexcept\n"),
    ("        static bool absSub_avx2(View in1, View in2, Span out)\n",
     "        static bool absSub_avx2(View in1, View in2, Span out) noexcept\n"),
    ("        static bool absAdd(View in1, View in2, Span out)\n",
     "        static bool absAdd(View in1, View in2, Span out) noexcept\n"),
    ("        static bool absSub(View in1, View in2, Span out)\n",
     "        static bool absSub(View in1, View in2, Span out) noexcept\n"),
    ("        static bool absSub1(View in1, Limb in2, Span out)\n",
     "        static bool absSub1(View in1, Limb in2, Span out) noexcept\n"),
    ("    static inline int64_t parseSIMD(const char *s, size_t &len) {",
     "    static inline int64_t parseSIMD(const char *s, size_t &len) noexcept {"),
    ("    void writeHint(const hint::Integer& val) {",
     "    void writeHint(const hint::Integer& val) noexcept {"),
    ("int main() {", "int main() noexcept {"),
]
v = base
for a, b in pairs:
    assert a in v, a
    v = v.replace(a, b)
open(r"E:\lc_boost\work\adddec_slim4.cpp", "w", encoding="latin-1").write(v)
print("slim4 written")
