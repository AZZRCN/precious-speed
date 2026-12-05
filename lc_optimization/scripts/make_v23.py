import sys
src = open(r"E:\lc_boost\work\addhex_v22.cpp", encoding="utf-8").read()
old = """        __builtin_prefetch(p + PF_DIST, 0, 0);
#ifdef PF_W
        __builtin_prefetch(out + PF_W, 1, 0);
#endif"""
new = """#if PF_EVERY > 1
        if ((t & (PF_EVERY - 1)) == 0) __builtin_prefetch(p + PF_DIST, 0, 0);
#else
        __builtin_prefetch(p + PF_DIST, 0, 0);
#endif"""
assert old in src
src = src.replace(old, new)
src = src.replace("#define PF_DIST 512", "#define PF_DIST 512\n#endif\n#ifndef PF_EVERY\n#define PF_EVERY 1")
src = src.replace('#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")\n','#pragma GCC target("avx2,bmi,bmi2,popcnt,lzcnt,tune=znver3")\n#ifndef PF_EVERY\n#define PF_EVERY 1\n#endif\n',1)
src = src.replace('#ifndef PF_EVERY\n#define PF_EVERY 1\n#endif\n#ifndef PF_DIST','#ifndef PF_DIST',1)
open(r"E:\lc_boost\work\addhex_v23.cpp","w",encoding="utf-8").write(src)
print("v23 written")
