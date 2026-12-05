import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/md_v7")
s = open(r"E:\lc_boost\work\md_v6.cpp", encoding="utf-8").read()   # v3 + SIMD 解析

# --- v5 的四步（注意 thread_local -> static，绝不删除）---
s = s.replace("#include <cstdint>", "#include <cstdint>\n#include <cstdlib>", 1)
n = 0
for pat, rep in [
    (r"new __m128d\[([^\]]+)\]\(\)", r"static_cast<__m128d *>(std::calloc(\1, sizeof(__m128d)))"),
    (r"new __m128d\[([^\]]+)\]", r"static_cast<__m128d *>(std::malloc((\1) * sizeof(__m128d)))"),
    (r"new char\[([^\]]+)\]", r"static_cast<char *>(std::malloc(\1))"),
    (r"new float64x2_t\[([^\]]+)\]\(\)", r"static_cast<float64x2_t *>(std::calloc(\1, sizeof(float64x2_t)))"),
    (r"new float64x2_t\[([^\]]+)\]", r"static_cast<float64x2_t *>(std::malloc((\1) * sizeof(float64x2_t)))"),
    (r"new std::complex<double>\[([^\]]+)\]\(\)", r"static_cast<std::complex<double> *>(std::calloc(\1, sizeof(std::complex<double>)))"),
    (r"new std::complex<double>\[([^\]]+)\]", r"static_cast<std::complex<double> *>(std::malloc((\1) * sizeof(std::complex<double>)))"),
    (r"delete\[\]\s*([A-Za-z_][A-Za-z0-9_]*)", r"std::free(\1)"),
]:
    s, k = re.subn(pat, rep, s)
    n += k
print("new/delete 替换:", n, " 残留 new:", len(re.findall(r"\bnew\s+[A-Za-z_]", s)))
s = s.replace("#include <iostream>\n", "", 2)
print("iostream 残留:", s.count("<iostream>"))
# static lambda -> 普通函数
OLD3 = """        static const bool ok = [] {
            const int fd = ::open("/sys/kernel/mm/transparent_hugepage/enabled", O_RDONLY);
            if (fd < 0) return errno != ENOENT;   // ENOENT = 老内核 THP，只能保守
            char buffer[128];
            const ssize_t n = ::read(fd, buffer, sizeof(buffer) - 1);
            ::close(fd);
            if (n <= 0) return true;
            buffer[n] = '\\0';
            return std::strstr(buffer, "[never]") == nullptr;
        }();
        return ok;"""
if OLD3 in s:
    s = s.replace(OLD3, "        return hugePagesProbe();", 1)
    a = "    inline bool hugePagesUsable() {"
    s = s.replace(a, """    inline bool hugePagesProbe() {
        const int fd = ::open("/sys/kernel/mm/transparent_hugepage/enabled", O_RDONLY);
        if (fd < 0) return errno != ENOENT;
        char buffer[128];
        const ssize_t n = ::read(fd, buffer, sizeof(buffer) - 1);
        ::close(fd);
        if (n <= 0) return true;
        buffer[n] = '\\0';
        return std::strstr(buffer, "[never]") == nullptr;
    }
""" + a, 1)
    print("lambda-static -> 函数 ✓")
# thread_local -> static（两条规则，避免 static static）
s = s.replace("static thread_local ", "static ")
s = s.replace("thread_local ", "static ")
s = s.replace("static DigitAllocator::Node* DigitAllocator::buckets", "DigitAllocator::Node* DigitAllocator::buckets")
print("thread_local 残留:", s.count("thread_local"), " static static:", s.count("static static"))
open(r"E:\lc_boost\work\md_v7.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_v7.cpp", f"{R}/src/md_v7.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_v7 src/md_v7.cpp 2>&1 | grep -E "error" | head -5; ls bin/md_v7 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-200:])
if "BUILD_OK" not in o:
    sys.exit(1)
names = run(c, f"cd {R}/cases_md && ls *.in | sed s/.in$//")[1].split()
bad = []
mx = 0
for nm in names:
    rc, o2, e2 = run(c, f"cd {R} && /usr/bin/time -v ./bin/md_v7 < cases_md/{nm}.in > /tmp/o.txt 2>/tmp/tv.txt; grep 'Maximum resident' /tmp/tv.txt; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o2:
        bad.append(nm)
    for line in o2.splitlines():
        if "Maximum resident" in line:
            mx = max(mx, int(line.split(":")[1].strip()))
print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}  峰值内存 max={mx/1024:.1f} MB")
print("ldd/syms:", run(c, f"cd {R} && ldd bin/md_v7 | wc -l; nm -u bin/md_v7 | grep -cE 'GLIBCXX|CXXABI'")[1].strip()[:80])
c.close()
