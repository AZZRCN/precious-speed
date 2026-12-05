import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v2.cpp", encoding="utf-8").read()
name = sys.argv[1] if len(sys.argv) > 1 else "dh_thp"
s = BASE

def rep(old, new):
    global s
    assert old in s, old[:80]
    s = s.replace(old, new, 1)

# 1) input/output buffers: make totals exact 2 MiB multiples
rep("static constexpr int PAD = 128;\n",
    "static constexpr int PAD = 128;\n// v3-THP: 大缓冲总尺寸补齐为 2 MiB 整数倍, 使 madvise(MADV_HUGEPAGE) 的整个 VMA 都能落大页\n")
rep("static constexpr int INCAP = 20 << 20;",
    "static constexpr int INBUF_TOTAL = 22 << 20;            // 2 MiB 整数倍\nstatic constexpr int INCAP = INBUF_TOTAL - 2 * PAD;")
rep("static constexpr int OUTCAP = 10 << 20;",
    "static constexpr int OUTBUF_TOTAL = 12 << 20;           // 2 MiB 整数倍\nstatic constexpr int OUTCAP = OUTBUF_TOTAL - 256;")
rep("alignas(HP) static char inbuf_[PAD + INCAP + PAD];",
    "alignas(HP) static char inbuf_[INBUF_TOTAL];")
rep("alignas(HP) static char outbuf[OUTCAP + 256];",
    "alignas(HP) static char outbuf[OUTBUF_TOTAL];")

# 2) limb arrays: pad every size to a 2 MiB multiple (1 limb = 8 B; 2 MiB = 262144 limbs)
rep("alignas(HP) static u64 A[MAXC + 8], B[MAXC + 8];",
    "static constexpr int L3 = 786432;      // 6 MiB,  >= MAXC + 8 (600008)\n"
    "static constexpr int L10 = 1310720;    // 10 MiB, >= 2*MAXC + 8192 (1208192)\n"
    "alignas(HP) static u64 A[L3], B[L3];")
rep("alignas(HP) static u64 Qout[MAXC + 8], Rout[MAXC + 8];",
    "alignas(HP) static u64 Qout[L3], Rout[L3];")
rep("alignas(HP) static u64 AN[2 * MAXC + 16], BN[MAXC + 8];",
    "alignas(HP) static u64 AN[L10], BN[L3];")
rep("alignas(HP) static u64 AS[2 * MAXC + 8192], BS[2 * MAXC + 8192];",
    "alignas(HP) static u64 AS[L10], BS[L10];")
rep("alignas(HP) static u64 VB[MAXC + 8192];",
    "alignas(HP) static u64 VB[L3];")

# 3) hugify the two FFT buffers that were missed
rep("    hugify(FMG1, sizeof FMG1); hugify(FMG2, sizeof FMG2);",
    "    hugify(FMG1, sizeof FMG1); hugify(FMG2, sizeof FMG2);\n    hugify(FMG3, sizeof FMG3); hugify(FMG4, sizeof FMG4);")

open(rf"D:\lc_bench\{name}.cpp", "w", encoding="utf-8").write(s)

c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp(); sftp.put(rf"D:\lc_bench\{name}.cpp", f"{R}/src/{name}.cpp"); sftp.close()
rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/{name} src/{name}.cpp 2>&1 | grep -E 'error' | head; ls bin/{name} 2>/dev/null || echo NOBIN", timeout=1200)
print(name, "BUILD", ("OK" if "NOBIN" not in out else "FAIL"))
if "NOBIN" not in out:
    for case in ["length_ratio_integer_00", "length_ratio_integer_01", "a_max_b_random_02"]:
        rc, o2, e2 = run(c, f"cd {R} && taskset -c 0 perf stat -e cycles,page-faults -x, -- ./bin/{name} < cases_dh/{case}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_dh/{case}.out && echo SAME || echo DIFF", timeout=900)
        print("  ", case, o2.strip().replace("\n", " | "), flush=True)
c.close()
