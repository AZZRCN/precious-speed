import re

txt = open(r"E:\lc_boost\work\adddec_v7.cpp", encoding="latin-1").read().splitlines()
for i, l in enumerate(txt):
    if re.search(r'\b(void|int|char|uint\d+_t|size_t|int64_t|bool|static)\b', l) and "(" in l and ";" not in l[:l.find("(")]:
        print(i + 1, l[:100])
