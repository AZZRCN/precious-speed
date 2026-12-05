import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
s = open(r"E:\lc_boost\deliver\MUL_DEC_v3.cpp", encoding="utf-8", errors="replace").read()

# 0) 需要 cstdlib
s = s.replace("#include <cstdint>", "#include <cstdint>\n#include <cstdlib>", 1)

# 1) new/delete -> malloc/free
n1 = 0
s, k = re.subn(r"new __m128d\[([^\]]+)\]\(\)", r"static_cast<__m128d *>(std::calloc(\1, sizeof(__m128d)))", s); n1 += k
s, k = re.subn(r"new __m128d\[([^\]]+)\]", r"static_cast<__m128d *>(std::malloc((\1) * sizeof(__m128d)))", s); n1 += k
s, k = re.subn(r"new char\[([^\]]+)\]", r"static_cast<char *>(std::malloc(\1))", s); n1 += k
s, k = re.subn(r"new float64x2_t\[([^\]]+)\]\(\)", r"static_cast<float64x2_t *>(std::calloc(\1, sizeof(float64x2_t)))", s); n1 += k
s, k = re.subn(r"new float64x2_t\[([^\]]+)\]", r"static_cast<float64x2_t *>(std::malloc((\1) * sizeof(float64x2_t)))", s); n1 += k
s, k = re.subn(r"new std::complex<double>\[([^\]]+)\]\(\)", r"static_cast<std::complex<double> *>(std::calloc(\1, sizeof(std::complex<double>)))", s); n1 += k
s, k = re.subn(r"new std::complex<double>\[([^\]]+)\]", r"static_cast<std::complex<double> *>(std::malloc((\1) * sizeof(std::complex<double>)))", s); n1 += k
s, k = re.subn(r"delete\[\]\s*([A-Za-z_][A-Za-z0-9_]*)", r"std::free(\1)", s); n1 += k
print("new/delete 替换:", n1, " 残留 new:", len(re.findall(r"\bnew\s+[A-Za-z_]", s)), " 残留 delete[]:", len(re.findall(r"delete\[\]", s)))

# 2) <iostream> -> 删除（只用 mmap+write）
s = s.replace("#include <iostream>\n", "", 2)
print("iostream 残留:", s.count("<iostream>"))

# 3) 函数内 static lambda -> 命名空间作用域变量（去 __cxa_guard_*）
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
    NEW3 = """        return hugePagesProbe();"""
    s = s.replace(OLD3, NEW3, 1)
    # 在 hugePagesUsable 之前插一个命名空间级变量
    anchor = "    inline bool hugePagesUsable() {"
    assert anchor in s
    s = s.replace(anchor, """    inline bool hugePagesProbe() {
        const int fd = ::open("/sys/kernel/mm/transparent_hugepage/enabled", O_RDONLY);
        if (fd < 0) return errno != ENOENT;
        char buffer[128];
        const ssize_t n = ::read(fd, buffer, sizeof(buffer) - 1);
        ::close(fd);
        if (n <= 0) return true;
        buffer[n] = '\\0';
        return std::strstr(buffer, "[never]") == nullptr;
    }
""" + anchor, 1)
    print("lambda-static 已改为函数调用")

# 4) thread_local 静态对象 -> 普通静态（去 __cxa_thread_atexit）
s = s.replace("static thread_local TransformHelper T = {};", "static TransformHelper T = {};")
s = s.replace("static thread_local Node* buckets[NumBuckets];", "static Node* buckets[NumBuckets];")
print("thread_local 残留:", s.count("thread_local"))
open(r"E:\lc_boost\work\md_v4.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_v4.cpp", f"{R}/src/md_v4.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_v4 src/md_v4.cpp 2>&1 | grep -E "error" | head -6; ls bin/md_v4 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-300:])
if "BUILD_OK" in o:
    print("--- 依赖 ---")
    print(run(c, f'cd {R} && ldd bin/md_v4 | wc -l; nm -u bin/md_v4 | grep -cE "GLIBCXX|CXXABI"; nm -u bin/md_v4 | grep -E "GLIBCXX|CXXABI" | head')[1][:600])
    names = run(c, f"cd {R} && ls cases_md/*.in | sed 's#cases_md/##;s#\\.in$##'")[1].split()
    bad = []
    for nm in names:
        rc, o2, e2 = run(c, f"cd {R} && ./bin/md_v4 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
        if "BAD" in o2:
            bad.append(nm)
    print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}")
    def stat(binary, case):
        rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, "
                             f"-- ./bin/{binary} < cases_md/{case}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
        d = {}
        for line in (o2 + e2).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
        return d
    for cs in ["max_max_06", "fft_killer_01", "large_small_00", "small_00"]:
        a = stat("md_base", cs); b = stat("md_v4", cs)
        print(f"  {cs:16s} cyc {a.get('cycles',0)/1e6:6.2f}M->{b.get('cycles',0)/1e6:6.2f}M "
              f"({(b.get('cycles',0)-a.get('cycles',0))/a.get('cycles',0)*100:+6.2f}%)  "
              f"ins {a.get('instructions',0)/1e6:6.1f}M->{b.get('instructions',0)/1e6:6.1f}M")
c.close()
