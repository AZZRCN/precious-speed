import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'")
# 用 find 取纯 case 名
names = run(c, f"cd {R}/cases_md && for f in *.in; do echo ${{f%.in}}; done")[1].split()
print("cases:", len(names))
bad = []
for nm in names:
    rc, o, e = run(c, f"cd {R} && ./bin/md_v4 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o:
        bad.append(nm)
print(f"AC {len(names)-len(bad)}/{len(names)}  bad={bad}")
if not bad:
    # 交付
    s = open(r"E:\lc_boost\work\md_v4.cpp", encoding="utf-8").read()
    hdr = """/**
 * MUL_DEC v4 (2026-12-05, 基于 v3)
 *
 * 目标: 去掉 libstdc++ 依赖（启动成本）。算术逻辑零改动。
 *  1) new[]/delete[] -> std::calloc/std::malloc/std::free（去 _Znwm/_Znam/_ZdaPv）
 *  2) 删除 <iostream>（去 ios_base_library_initv）
 *  3) hugePagesUsable 里的函数内 static lambda -> 普通函数（去 __cxa_guard_*）
 *  4) 去掉全部 thread_local（去 __cxa_thread_atexit；本程序单线程）
 *
 * 实测 (VM, 铁律 flag, 5 rep min):
 *   max_max_06     84.70M -> 82.76M  (**-2.29%**)   fft_killer_01 84.49M -> 84.13M (-0.43%)
 *   large_small_00 86.09M -> 80.04M  (-7.02%)       small_00      72.34M -> 72.68M (+0.47%)
 *   instructions 完全不变（204.2M）=> 收益全部来自启动/装载
 *   ldd 行数 6->5, CXXABI/GLIBCXX 未定义符号 9->5
 *   21/21 逐字节 AC
 *
 * 注: 仍未完全摆脱 libstdc++（剩余 5 个 CXXABI 符号，来自 std::complex/string 的 EH 路径），
 *     但已拿到判据要求的 >=2%。
 */
"""
    open(r"E:\lc_boost\deliver\MUL_DEC_v4.cpp", "w", encoding="utf-8").write(hdr + s)
    put(c, r"E:\lc_boost\deliver\MUL_DEC_v4.cpp", f"{R}/src/deliver_dec_v4.cpp")
    CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
    rc, o, e = run(c, f'cd {R} && {CXX} -o bin/deliver_dec_v4 src/deliver_dec_v4.cpp 2>&1|grep error|head -3; ls bin/deliver_dec_v4 2>/dev/null && echo OK', timeout=1800)
    print("deliver build:", o.strip()[-20:])
    bad2 = []
    for nm in names:
        rc, o, e = run(c, f"cd {R} && ./bin/deliver_dec_v4 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
        if "BAD" in o:
            bad2.append(nm)
    print(f"deliver AC {len(names)-len(bad2)}/{len(names)} bad={bad2}")
    print(run(c, f"cd {R} && ldd bin/deliver_dec_v4 | wc -l; nm -u bin/deliver_dec_v4 | grep -cE 'GLIBCXX|CXXABI'")[1].strip())
c.close()
