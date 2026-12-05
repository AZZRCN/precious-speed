import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
bins = ["ADD_HEX_v31","MUL_HEX_v6b","DIV_HEX_v4","MUL_DEC_v3","ADD_DEC_v5"]
for b in bins:
    rc,o,e = run(c, f"cd {R} && ls bin/{b} 2>/dev/null && (ldd bin/{b} | wc -l; ldd bin/{b} | grep -c libstdc++; nm -u bin/{b} 2>/dev/null | grep -c 'GLIBCXX\|CXXABI') || echo MISSING", timeout=300)
    parts=[x.strip() for x in o.split() if x.strip()]
    print(f"{b:14s} {'libs='+parts[0] if parts else 'MISSING':10s} libstdc++={parts[1] if len(parts)>1 else '?'}  cxx_syms={parts[2] if len(parts)>2 else '?'}")
c.close()
