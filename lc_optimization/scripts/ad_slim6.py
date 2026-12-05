import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

R = "/home/azzr/lc"
c = connect()


def sh(cmd, timeout=900):
    rc, o, e = run(c, cmd, timeout=timeout, quiet=True)
    return o + e


o = sh(f"cd {R} && objdump -dr --no-show-raw-insn bin/slim > /tmp/slim.dis; python3 - <<'EOF'\n"
       "import re\n"
       "func=None\n"
       "hits={}\n"
       "for l in open('/tmp/slim.dis'):\n"
       "    m=re.match(r'^[0-9a-f]+ <([^>]+)>:', l)\n"
       "    if m: func=m.group(1)\n"
       "    for sym in ('__cxa_guard_acquire','__cxa_thread_atexit','__gxx_personality_v0','__cxa_atexit'):\n"
       "        if sym in l and 'call' in l: hits.setdefault(sym,[]).append(func)\n"
       "for k,v in hits.items():\n"
       "    print(k, len(v))\n"
       "    for f in sorted(set(v))[:12]: print('   ', f[:100])\n"
       "EOF")
print(o[:4000])
c.close()
