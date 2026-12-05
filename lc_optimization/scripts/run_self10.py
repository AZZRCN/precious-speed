import sys
sys.path.insert(0, r"E:\lc_boost\work")
import mh
from vm import run, put

R = "/home/azzr/lc"
c = mh.connect()
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"

src = open(r"E:\lc_boost\work\v10.cpp", encoding="utf-8").read()
# 把自测的尺寸范围推到 u > 61440 (触发 k=17 + path 3), 并且结束条件放宽
old = "    for (int na = 64; na <= 24000; na = na + 1 + na / 23) {"
assert old in src, "selftest loop"
src = src.replace(old, "    for (int na = 64; na <= 40000; na = na + 1 + na / 23) {", 1)
old2 = "        if (na + nb >= (1 << 16)) break;"
assert old2 in src
src = src.replace(old2, "        if (na + nb >= (1 << 16)) break;", 1)
# 只保留 u > 60000 的 case 做端到端 (前面的分层自测跳过, 省时间)
src = src.replace("    discover(3, 16u);\n    discover(5, 16u);", "    if (argc > 1) discover(3, 16u);\n    if (argc > 1) discover(5, 16u);", 1)
src = src.replace("    for (u32 n : {64u, 256u}) stage += blk_test(n);\n"
                  "    for (int R : {3, 5}) stage += map_test(R, 64u);\n"
                  "    for (int R : {3, 5}) for (u32 m : {64u, 256u}) stage += rt_test(R, m);\n"
                  "    for (int R : {3, 5}) for (u32 m : {64u, 256u}) stage += conv_test(R, m);",
                  "    if (argc > 1) {\n"
                  "    for (u32 n : {64u, 256u}) stage += blk_test(n);\n"
                  "    for (int R : {3, 5}) stage += map_test(R, 64u);\n"
                  "    for (int R : {3, 5}) for (u32 m : {64u, 256u}) stage += rt_test(R, m);\n"
                  "    for (int R : {3, 5}) for (u32 m : {64u, 256u}) stage += conv_test(R, m);\n"
                  "    }", 1)
src = src.replace("int main() {\n    std::mt19937_64 rng(12345);", "int main(int argc, char**) {\n    std::mt19937_64 rng(12345);", 1)
# 只打印 u>60000 的 FAIL / 统计
src = src.replace('if (!ok) fprintf(stderr, "FAIL path=%d na=%d nb=%d u=%zu k=%d lm=%u m=%u\\n",',
                  'if (!ok || (na + nb) > 60000) fprintf(stderr, "%s path=%d na=%d nb=%d u=%zu k=%d lm=%u\\n", ok ? "OK  " : "FAIL",', 1)
open(r"E:\lc_boost\work\v10self.cpp", "w", encoding="utf-8").write(src)
put(c, r"E:\lc_boost\work\v10self.cpp", f"{R}/src/v10self.cpp")
print(run(c, f"cd {R} && {CXX} -DV16_SELFTEST -o bin/v10self src/v10self.cpp 2>&1 | grep error | head -5; "
             f"test -f bin/v10self && echo BUILD_OK", timeout=600)[1].strip())
rc, o, e = run(c, f"cd {R} && ./bin/v10self 2>&1 | tail -25", timeout=1200)
print(o)
c.close()
