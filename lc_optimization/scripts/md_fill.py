import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
SRC = r"E:\precious_speed\BEST_20260913\MUL.CPP"
s = open(SRC, encoding="utf-8", errors="replace").read()

# resize 打印 (含利用率)
OLD = "        void resize(std::uint32_t transformLength) {"
NEW = ("        void resize(std::uint32_t transformLength) {\n"
       "            fprintf(stderr, \"PROBE_RESIZE transformLength=%u\\n\", transformLength);\n")
assert OLD in s
s = s.replace(OLD, NEW, 1)

# 两处分块点: chunkSize = other.length
OLD2 = "            const std::uint32_t chunkSize = other.length;"
assert s.count(OLD2) >= 1
NEW2 = ("            const std::uint32_t chunkSize = other.length;\n"
        "            fprintf(stderr, \"PROBE_CHUNK len=%u other=%u chunk=%u fullRes=%u\\n\",\n"
        "                    length, other.length, chunkSize, chunkSize * 2);")
s = s.replace(OLD2, NEW2, 1)

# 平衡路径的乘法入口: 打印 length/other.length (找 transformLength 上游)
OLD3 = "if (length < BruteforceThreshold || other.length < BruteforceThreshold)"
NEW3 = ("fprintf(stderr, \"PROBE_MUL length=%u other=%u\\n\", length, other.length), "
        "if (length < BruteforceThreshold || other.length < BruteforceThreshold)")
s = s.replace(OLD3, NEW3, 1)

open(r"E:\lc_boost\work\md_probe3.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_probe3.cpp", f"{R}/src/md_probe3.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_probe3 src/md_probe3.cpp 2>&1|grep -E "error"|head -3; '
                  f'for cs in large_small_00 max_max_06 fft_killer_01 max_max_07; do echo "=== $cs"; '
                  f'./bin/md_probe3 < cases_md/$cs.in > /dev/null 2>&1 || true; ./bin/md_probe3 < cases_md/$cs.in 2>&1 >/dev/null | head -14; done', timeout=1800)
print(o.strip()[:2200])
c.close()
