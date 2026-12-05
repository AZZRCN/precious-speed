import paramiko, sys
c = paramiko.SSHClient(); c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect("192.168.1.55", username="azzr", password="1234", timeout=20)
cmds = [
    "lscpu | head -20",
    "grep -o 'avx2\\|avx512f\\|bmi2' /proc/cpuinfo | sort -u | tr '\\n' ' '; echo",
    "cat > /tmp/t.c <<'EOF'\n#include <stdio.h>\nint main(){volatile long s=0; for(long i=0;i<100000000L;i++) s+=i; printf(\"%ld\\n\",s); return 0;}\nEOF\ngcc -O2 /tmp/t.c -o /tmp/t && /tmp/t > /dev/null",
    "perf stat -e cycles,instructions,branches,branch-misses /tmp/t 2>&1 | tail -12",
    "perf stat -e task-clock,cycles,instructions -- sleep 0.1 2>&1 | tail -8",
]
for cmd in cmds:
    stdin, stdout, stderr = c.exec_command(cmd, timeout=120)
    out = stdout.read().decode(errors="replace").strip()
    err = stderr.read().decode(errors="replace").strip()
    print(f"$ {cmd[:60]}\n{out}\n{err}\n" if err else f"$ {cmd[:60]}\n{out}\n")
c.close()
