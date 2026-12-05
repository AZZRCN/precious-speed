base = open(r"E:\lc_boost\work\addhex_v32.cpp", encoding="utf-8").read()


def w(name, s):
    assert s != base or name.endswith("_same")
    open(r"E:\lc_boost\work\addhex_%s.cpp" % name, "w", encoding="utf-8").write(s)
    print("wrote", name)


for d in (768, 1024, 2048):
    w("pf%d" % d, base.replace("#define PF_DIST 512", "#define PF_DIST %d" % d))

# PF_W variants: enable write prefetch with distance X
for d in (256, 512, 1024):
    s = base.replace("#define PF_DIST 512", "#define PF_DIST 512\n#define PF_W %d" % d)
    w("pfw%d" % d, s)
