import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
SRC = r"E:\precious_speed\BEST_20260913\MUL.CPP"
s = open(SRC, encoding="utf-8", errors="replace").read()
# 在 resize 里打印 transformLength
OLD = "        void resize(std::uint32_t transformLength) {"
NEW = ("        void resize(std::uint32_t transformLength) {\n"
       "            fprintf(stderr, \"PROBE transformLength=%u  bytes/buffer=%zu  x2=%.1f MB\\n\",\n"
       "                    transformLength, std::size_t(transformLength) * sizeof(__m128d),\n"
       "                    double(std::size_t(transformLength) * sizeof(__m128d)) * 2 / 1048576.0);\n")
assert OLD in s
s = s.replace(OLD, NEW, 1)
open(r"E:\lc_boost\work\md_probe2.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_probe2.cpp", f"{R}/src/md_probe2.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_probe2 src/md_probe2.cpp 2>&1 | grep -E "error" | head -3; '
                  f'for cs in large_small_00 max_max_06 fft_killer_01; do echo "== $cs"; ./bin/md_probe2 < cases_md/$cs.in > /dev/null; done', timeout=1800)
print(o.strip()[:900])
c.close()
