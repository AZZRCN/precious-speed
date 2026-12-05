import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/md_v9")
s = open(r"E:\lc_boost\work\md_v8.cpp", encoding="utf-8").read()
# 删掉 operator std::string() 方法（死代码：只被 VALIDITY_CHECK 错误消息用，而那是编译期关掉的）
lines = s.splitlines()
out = []
i = 0
removed = 0
while i < len(lines):
    l = lines[i]
    if "operator std::string()" in l and "{" in l:
        # 跳到匹配的右括号（同缩进）
        depth = l.count("{") - l.count("}")
        i += 1
        while i < len(lines) and depth > 0:
            depth += lines[i].count("{") - lines[i].count("}")
            i += 1
        removed += 1
        continue
    out.append(l)
    i += 1
s = "\n".join(out)
print("removed operator std::string():", removed, " std::string 残留:", s.count("std::string"))
open(r"E:\lc_boost\work\md_v9.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_v9.cpp", f"{R}/src/md_v9.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_v9 src/md_v9.cpp 2>&1 | grep -E "error" | head -6; ls bin/md_v9 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-300:])
if "BUILD_OK" in o:
    print("syms:", run(c, f"cd {R} && nm -u bin/md_v9 | grep -cE 'GLIBCXX|CXXABI'; ldd bin/md_v9 | wc -l; "
                         f"nm -u bin/md_v9 | grep -E 'GLIBCXX|CXXABI'")[1].strip()[:400])
c.close()
