import sys, re
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run, put, REMOTE

c = connect()
put(c, r"E:\lc_boost\deliver\ADD_DEC_v7.cpp", f"{REMOTE}/src/ADD_DEC_v7ref.cpp")
run(c, f"cd {REMOTE} && g++ -O2 -std=c++23 -march=znver3 -o bin/adddec_v7ref src/ADD_DEC_v7ref.cpp && echo BUILT_V7", timeout=180)

# 1) pipe mode correctness
cmd = f'''cd {REMOTE}
pkill -9 -f '[l]c/bin/' 2>/dev/null
fail=0
for f in cases_ad/*.in; do
  b=${{f%.in}}
  cat "$f" | ./bin/adddec_v8dec > out/v8dec.tmp 2>/dev/null
  if ! cmp -s out/v8dec.tmp "$b.out"; then echo "PIPE FAIL $b"; fail=$((fail+1)); fi
done
echo "PIPE_FAILCOUNT=$fail"
'''
run(c, cmd, timeout=300)

# 2) perf A/B interleaved, 5 reps each
cmd = f'''cd {REMOTE}
for rep in 1 2 3 4 5; do
  for bin in adddec_v7ref adddec_v8dec; do
    perf stat -e instructions,cycles -x, -o out/perf.txt ./bin/$bin < cases_ad/small_00.in > /dev/null 2>/dev/null
    echo -n "$rep $bin "
    grep -E 'instructions|cycles' out/perf.txt | awk -F, '{{gsub(/ /,"",$1); printf "%s ", $1}}' ; echo ""
  done
done
'''
rc, out, err = run(c, cmd, timeout=600)
c.close()
