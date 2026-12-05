import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"

src = open(r"E:\lc_boost\deliver\MUL_HEX_v4.cpp", encoding="utf-8").read()   # 原始 v4, 不带我的改动
# 只跑混合档的分层自测 (conv/rt/map) 在大 m 上
old = "    for (int R : {3, 5}) for (u32 m : {64u, 256u}) stage += conv_test(R, m);"
assert old in src
src = src.replace(old, "    for (int R : {3, 5}) for (u32 m : {64u, 256u, 512u, 1024u, 2048u, 4096u}) stage += conv_test(R, m);", 1)
old = "    for (int R : {3, 5}) for (u32 m : {64u, 256u}) stage += rt_test(R, m);"
src = src.replace(old, "    for (int R : {3, 5}) for (u32 m : {64u, 256u, 1024u, 4096u}) stage += rt_test(R, m);", 1)
open(r"E:\lc_boost\work\v4mix.cpp", "w", encoding="utf-8").write(src)
put(c, r"E:\lc_boost\work\v4mix.cpp", f"{R}/src/v4mix.cpp")
print(run(c, f"cd {R} && {CXX} -DV16_SELFTEST -o bin/v4mix src/v4mix.cpp 2>&1 | grep error | head -3; "
             f"test -f bin/v4mix && echo BUILD_OK", timeout=600)[1].strip())
rc, o, e = run(c, f"cd {R} && ./bin/v4mix 2>&1 | grep -E 'conv|rt |stage' | head -40", timeout=1200)
print(o)
c.close()
