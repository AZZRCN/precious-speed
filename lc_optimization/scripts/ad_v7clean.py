"""v7 clean: remove dead functions from the ADD section."""
import re
import sys

p = r"E:\lc_boost\work\adddec_v7.cpp"
text = open(p, encoding="latin-1").read()
lines = text.split("\n")

DEAD = [
    "    void writeHint(const hint::Integer& val) {",
    "    static inline size_t swarTokenLen(const char *p) {",
    "    static inline void parseInteger(hint::Integer &out) {",
    "    static inline bool tryParseI64Unchecked(const char *start, size_t len, int64_t &val) {",
    "    static inline uint64_t parse8SWAR_u64(uint64_t u) {",
    "    static inline int64_t parsePositiveUntilNondigit(const char *s, size_t &len) {",
    "    static inline int64_t parseSIMD(const char *s, size_t &len) {",
    "    static inline void writeI64(int64_t val) {",
    "    static inline void writeI64NL(int64_t val) {",
    "    static inline void readToken(const char *&ptr, size_t &len) {",
]

removed = 0
for sig in DEAD:
    idx = None
    for i, l in enumerate(lines):
        if l.startswith(sig):
            idx = i
            break
    if idx is None:
        print("not found:", sig[:60])
        continue
    j = idx + 1
    while j < len(lines) and lines[j] != "    }":
        j += 1
    if j >= len(lines):
        print("no end for", sig[:60])
        continue
    # also drop one trailing blank line
    end = j + 1
    if end < len(lines) and lines[end].strip() == "":
        end += 1
    del lines[idx:end]
    removed += 1
print("removed", removed, "functions")
open(p, "w", encoding="latin-1").write("\n".join(lines))
