# -*- coding: utf-8 -*-
"""v11 pragma sweep: inject #pragma GCC optimize(...) into v10."""
base = open(r"E:\lc_boost\work\adddec_v10.cpp", encoding="latin-1").read()
anchor = '#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")'
assert anchor in base
combos = {
    "o3": ['O3'],
    "o3u": ['O3', 'unroll-loops'],
    "o3uv": ['O3', 'unroll-loops', 'tree-vectorize'],
    "o3uf": ['O3', 'unroll-loops', 'inline-functions', 'ipa-cp-clone'],
}
for name, opts in combos.items():
    prag = "".join('#pragma GCC optimize("%s")\n' % o for o in opts)
    s = base.replace(anchor, prag + anchor, 1)
    open(rf"E:\lc_boost\work\adddec_v11_{name}.cpp", "w", encoding="latin-1").write(s)
    print(name, "written")
