"""slim3: add noexcept to the few emitted functions so GCC emits no EH landing pad
(the judge's flags cannot use -fno-exceptions)."""
base = open(r"E:\lc_boost\work\adddec_slim2.cpp", encoding="latin-1").read()

pairs = [
    ("        size_t writeTo(char* out) const\n", "        size_t writeTo(char* out) const noexcept\n"),
    ("        void fromCharRange(const char* start, const char* end)\n",
     "        void fromCharRange(const char* start, const char* end) noexcept\n"),
    ("        Integer &operator+=(const Integer &input)\n",
     "        Integer &operator+=(const Integer &input) noexcept\n"),
    ("    static void adSlowLine(hint::Integer &a, hint::Integer &b) {",
     "    static void adSlowLine(hint::Integer &a, hint::Integer &b) noexcept {"),
]
v = base
for a, b in pairs:
    assert a in v, a
    v = v.replace(a, b)
open(r"E:\lc_boost\work\adddec_slim3.cpp", "w", encoding="latin-1").write(v)
print("slim3 written")
