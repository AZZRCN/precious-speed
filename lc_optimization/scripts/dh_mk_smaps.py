import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

BASE = open(r"E:\lc_boost\deliver\DIV_HEX_v2.cpp", encoding="utf-8").read()
OLD = "    flush_out();   // 刷出最后一个 query 的输出"
assert OLD in BASE
ADD = (
    '    if (getenv("SMAPS")) { FILE* sf = fopen("/proc/self/smaps_rollup", "r"); char ln[256];\n'
    '        while (sf && fgets(ln, sizeof ln, sf)) if (!strncmp(ln, "AnonHugePages:", 14) || !strncmp(ln, "Rss:", 4)) fputs(ln, stderr);\n'
    '        if (sf) fclose(sf); }\n'
)
s = BASE.replace(OLD, ADD + OLD, 1)
if "#include <cstdio>" not in s:
    s = s.replace("#include <cstdlib>", "#include <cstdlib>\n#include <cstdio>", 1)
open(r"D:\lc_bench\dh_smaps.cpp", "w", encoding="utf-8").write(s)

c = connect(); R = "/home/azzr/lc"
sftp = c.open_sftp(); sftp.put(r"D:\lc_bench\dh_smaps.cpp", f"{R}/src/dh_smaps.cpp"); sftp.close()
rc, out, err = run(c, f"cd {R} && g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3 -o bin/dh_smaps src/dh_smaps.cpp 2>&1 | grep error | head -5; ls bin/dh_smaps 2>/dev/null || echo NOBIN", timeout=1200)
print(out.strip()[-200:])
if "NOBIN" not in out:
    rc, o2, e2 = run(c, f"cd {R} && SMAPS=1 taskset -c 0 ./bin/dh_smaps < cases_dh/length_ratio_integer_00.in > /dev/null", timeout=900)
    print("lri00 smaps:", o2, e2)
print(run(c, f"cd {R} && nm -n bin/dh_smaps | grep -E ' (FB|GB|WORK|AS|BS|inbuf_|outbuf|A|B|Qout|Rout|AN|BN|VB|FMG1|FMG2|FMG3|FMG4)$'", timeout=120)[1])
c.close()
