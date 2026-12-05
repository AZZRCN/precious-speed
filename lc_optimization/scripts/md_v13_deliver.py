import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
s = open(r"E:\lc_boost\work\md_v13.cpp", encoding="utf-8").read()
hdr = """/**
 * MUL_DEC v13 (2026-12-05) —— 去 libstdc++ 终版：CXXABI/GLIBCXX 未定义符号 **0 个**
 *
 * 在 v6（v3 + SIMD 十进制解析）基础上，完成整条 libstdc++ 清除链：
 *  1) new[]/delete[] -> calloc/malloc/free（42 处）· 删 <iostream>
 *  2) **thread_local -> static**（不是删除！删除会让 cachedFirst/firstArray 等缓存指针
 *     退化成普通局部变量 => 每次调用重新分配、旧的泄漏 => v4 的 833MB~1024MB MLE）
 *  3) std::complex<double> -> POD `struct Cpxd`（50 处）+ polar/conj 同名 shim（算术完全一致）
 *  4) 删除 2 个 operator std::string()（死代码）
 *  5) main 的 static a/b/t/sa/sb -> 文件作用域（去 2 个 __cxa_guard_*）
 *  6) hugePagesUsable() 的函数内 `static const bool ok`（lambda）-> 命名空间作用域变量
 *     （去最后 1 个 __cxa_guard_*）
 *  7) DigitAllocator::allocate 的 ::operator new -> std::malloc（去 _Znwm）
 *  8) **自己提供空的 `__gxx_personality_v0` 定义**：.eh_frame 的 CIE 引用了它，
 *     但本程序无 try/catch（无 LSDA、无重定位）=> 空定义即可让 libstdc++ 不再是 NEEDED
 *
 * 实测 (VM, 铁律 flag, 5 rep min / 10 rep 交错, 21/21 逐字节 AC):
 *   nm -u | grep -cE 'GLIBCXX|CXXABI' = **0**
 *   ldd = 5 行 (vdso/libm/libgcc_s/libc/ld；libstdc++ 已消失)
 *   T=0 (空输入) cycles: 4,182,465 -> **2,620,658 (-1.56M, -0.45ms)**
 *   max_max_06 : v6 min 84.62M / med 85.26M -> **min 80.22M / med 83.46M (-5.20% / -2.11%)**
 *   fft_killer_01: 82.81M -> 80.94M (-2.26%)
 *   instructions : 201.8M -> 199.2M (-1.3%)
 *   峰值内存     : **34.4 MB**（比 v6 的 36MB 还低）
 *
 * 按 judge_ms = cycles/3.5e6 + 1 的实测模型：80.22M -> 23.9ms => **judge 24ms 档（0.024）**
 */
"""
open(r"E:\lc_boost\deliver\MUL_DEC_v13.cpp", "w", encoding="utf-8").write(hdr + s)
put(c, r"E:\lc_boost\deliver\MUL_DEC_v13.cpp", f"{R}/src/deliver_dec_v13.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/deliver_dec_v13 src/deliver_dec_v13.cpp 2>&1|grep error|head -3; ls bin/deliver_dec_v13 2>/dev/null && echo OK', timeout=1800)
print("deliver build:", o.strip()[-12:])
names = run(c, f"cd {R}/cases_md && ls *.in | sed s/.in$//")[1].split()
bad = []
mx = 0
for nm in names:
    rc, o2, e2 = run(c, f"cd {R} && /usr/bin/time -v ./bin/deliver_dec_v13 < cases_md/{nm}.in > /tmp/o.txt 2>/tmp/tv.txt; grep 'Maximum resident' /tmp/tv.txt; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o2:
        bad.append(nm)
    for line in o2.splitlines():
        if "Maximum resident" in line:
            mx = max(mx, int(line.split(":")[1].strip()))
print(f"deliver AC {len(names)-len(bad)}/{len(names)} bad={bad}  峰值内存 max={mx/1024:.1f} MB")
print("syms/ldd:", run(c, f"cd {R} && nm -u bin/deliver_dec_v13 | grep -cE 'GLIBCXX|CXXABI'; ldd bin/deliver_dec_v13 | wc -l")[1].strip()[:40])
c.close()
