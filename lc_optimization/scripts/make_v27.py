src = open(r"E:\lc_boost\work\addhex_v25.cpp", encoding="utf-8").read()
old = """        uint64_t rh, rl;
        int sign;
        if (sa == sb) {
            rl = al + bl;
            rh = ah + bh + (rl < al);
            sign = sa;
        } else {
            bool age = (ah != bh) ? (ah > bh) : (al >= bl);
            if (age) {
                rl = al - bl;
                rh = ah - bh - (al < bl);
                sign = sa;
            } else {
                rl = bl - al;
                rh = bh - ah - (bl < al);
                sign = sb;
            }
        }"""
new = """        uint64_t rh, rl;
        int sign;
        {
            uint64_t srl = al + bl, srh = ah + bh + (al + bl < al);
            uint64_t d1l = al - bl, d1h = ah - bh - (al < bl);
            uint64_t d2l = bl - al, d2h = bh - ah - (bl < al);
            bool ge = (ah != bh) ? (ah > bh) : (al >= bl);
            bool diff = (sa != sb);
            uint64_t ml = ge ? d1l : d2l, mh = ge ? d1h : d2h;
            rl = diff ? ml : srl;
            rh = diff ? mh : srh;
            sign = diff ? (ge ? sa : sb) : sa;
        }"""
assert old in src
open(r"E:\lc_boost\work\addhex_v27.cpp","w",encoding="utf-8").write(src.replace(old, new))
print("v27 written")
