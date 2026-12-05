import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put

R = "/home/azzr/lc"
c = connect()
run(c, "pkill -9 -f 'lc/bin/'; rm -f /home/azzr/lc/bin/md_v6")
s = open(r"E:\lc_boost\deliver\MUL_DEC_v3.cpp", encoding="utf-8", errors="replace").read()
OLD = ('        for (const char* position = value + (stringLength & 7); currentDigit != digits; '
       '*--currentDigit = detail::I(position) * 1000000 + detail::I(position + 2) * 10000 + '
       'detail::I(position + 4) * 100 + detail::I(position + 6), position += 8);')
assert OLD in s, "解析循环未匹配"
NEW = r'''        {
            const char* position = value + (stringLength & 7);
            const char* const positionEnd = value + stringLength;
            // SIMD: 16 个十进制字符 -> 2 个 base-1e8 limb (低位字节在前: '1' 更显著)
            //   字节 -> 2位组(maddubs [10,1]) -> 4位组(madd [100,1]) -> pack 16bit -> 8位组(madd [10000,1])
            while (position + 16 <= positionEnd && (currentDigit - digits) >= 2)
            {
                const __m128i c  = _mm_loadu_si128(reinterpret_cast<const __m128i*>(position));
                const __m128i d  = _mm_sub_epi8(c, _mm_set1_epi8('0'));
                const __m128i p2 = _mm_maddubs_epi16(d, _mm_set1_epi16(0x010A));      // [10,1]
                const __m128i p4 = _mm_madd_epi16(p2, _mm_set1_epi32(0x00010064));    // [100,1]
                const __m128i pk = _mm_packus_epi32(p4, p4);
                const __m128i p8 = _mm_madd_epi16(pk, _mm_set1_epi32(0x00012710));    // [10000,1]
                const std::uint64_t pair = std::uint64_t(_mm_cvtsi128_si64(p8));
                currentDigit -= 2;
                currentDigit[1] = std::uint32_t(pair >> 32);   // 本文块的高 8 位
                currentDigit[0] = std::uint32_t(pair);         // 本文块的低 8 位
                position += 16;
            }
            for (; currentDigit != digits; *--currentDigit = detail::I(position) * 1000000 + detail::I(position + 2) * 10000 + detail::I(position + 4) * 100 + detail::I(position + 6), position += 8);
        }'''
s = s.replace(OLD, NEW, 1)
open(r"E:\lc_boost\work\md_v6.cpp", "w", encoding="utf-8").write(s)
put(c, r"E:\lc_boost\work\md_v6.cpp", f"{R}/src/md_v6.cpp")
CXX = "g++ -O2 -std=gnu++23 -DEVAL -DONLINE_JUDGE -march=znver3"
rc, o, e = run(c, f'cd {R} && {CXX} -o bin/md_v6 src/md_v6.cpp 2>&1 | grep -E "error" | head -5; ls bin/md_v6 2>/dev/null && echo BUILD_OK', timeout=1800)
print("build:", o.strip()[-200:])
if "BUILD_OK" not in o:
    sys.exit(1)
names = run(c, f"cd {R}/cases_md && ls *.in | sed s/.in$//")[1].split()
bad = []
for nm in names:
    rc, o2, e2 = run(c, f"cd {R} && ./bin/md_v6 < cases_md/{nm}.in > /tmp/o.txt 2>/dev/null; cmp -s /tmp/o.txt cases_md/{nm}.out && echo AC || echo BAD")
    if "BAD" in o2:
        bad.append(nm)
print(f"AC {len(names)-len(bad)}/{len(names)} bad={bad}")
if not bad:
    def stat(b, cs):
        rc, o2, e2 = run(c, f"cd {R} && for i in 1 2 3 4 5; do taskset -c 0 perf stat -e cycles,instructions -x, "
                            f"-- ./bin/{b} < cases_md/{cs}.in > /dev/null 2>/tmp/s.txt; cat /tmp/s.txt; done", timeout=900)
        d = {}
        for line in (o2 + e2).splitlines():
            p = line.split(",")
            if len(p) >= 3 and p[0].isdigit():
                d[p[2]] = min(d.get(p[2], 1 << 62), int(p[0]))
        return d
    for cs in ["max_max_06", "fft_killer_01", "large_small_00", "max_max_00"]:
        a = stat("md_base", cs)
        b = stat("md_v6", cs)
        ca, cb = a.get("cycles", 1), b.get("cycles", 1)
        print(f"  {cs:16s} cyc {ca/1e6:7.2f}M -> {cb/1e6:7.2f}M ({(cb-ca)/ca*100:+6.2f}%)  "
              f"IPC {a.get('instructions',1)/ca:.2f} -> {b.get('instructions',1)/cb:.2f}")
    print("峰值内存:", run(c, f"cd {R} && /usr/bin/time -v ./bin/md_v6 < cases_md/max_max_06.in > /dev/null 2>/tmp/tv.txt; grep 'Maximum resident' /tmp/tv.txt")[1].strip()[:60])
c.close()
