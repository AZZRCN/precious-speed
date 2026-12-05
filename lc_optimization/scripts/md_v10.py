import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/md_v10")
s = open(r"E:\lc_boost\work\md_v9.cpp", encoding="utf-8").read()

# (a) main 里的 static 变量（带动态初始化的 a/b 触发 guard）-> 文件作用域
OLD_A = """    static std::uint32_t t;
    static UnsignedInteger a, b;
    static bool sa, sb;"""
assert OLD_A in s, "main statics 未匹配"
s = s.replace(OLD_A, """    t = 0; a = UnsignedInteger(); b = UnsignedInteger(); sa = sb = false;""", 1)
# 在 main 之前加文件作用域变量
i = s.index("int main() {")
s = s[:i] + "static std::uint32_t t;\nstatic UnsignedInteger a, b;\nstatic bool sa, sb;\n\n" + s[i:]

# (b) hugePagesUsable 的 static bool ok -> 命名空间作用域
OLD_B = """        static const bool ok = hugePagesProbe();
        return ok;"""
if OLD_B in s:
    s = s.replace(OLD_B, "        return hugePagesOk;", 1)
    # 在 hugePagesProbe 前加命名空间变量
    a = "    inline bool hugePagesProbe() {"
    s = s.replace(a, "    static const bool hugePagesOk = hugePagesProbe();\n" + a, 1)
    print("(b) applied")
else:
    # 找实际形态
    m = re.search(r"inline bool hugePagesUsable\(\) \{[\s\S]{0,400}?\n    \}", s)
    print("(b) 实际形态:", (m.group(0)[:260] if m else "未找到"))
open(r"E:\lc_boost\work\md_v10.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_v10.cpp", f"{R}/src/md_v10.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_v10 src/md_v10.cpp 2>&1 | grep -E "error" | head -5; ls bin/md_v10 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-300:])
if "BUILD_OK" in o:
    print(run(c, f"cd {R} && nm -u bin/md_v10 | grep -E 'GLIBCXX|CXXABI'; echo ---; ldd bin/md_v10 | wc -l")[1].strip()[:400])
c.close()
