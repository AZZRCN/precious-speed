import sys, os, subprocess
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

# 1) 读 vm.py 凭据
v = open(r"E:\lc_boost\work\vm.py", encoding="utf-8").read()
import re
print("vm.py 关键行:")
for l in v.splitlines():
    if re.search(r"connect|password|username|host|192\.168", l):
        print("  ", l.strip()[:110])

# 2) 生成 key (若无)
key = os.path.expanduser(r"~/.ssh/id_ed25519")
os.makedirs(os.path.dirname(key), exist_ok=True)
if not os.path.exists(key):
    subprocess.run(["ssh-keygen", "-t", "ed25519", "-N", "", "-f", key], check=True, capture_output=True)
pub = open(key + ".pub", encoding="utf-8").read().strip()
print("pubkey:", pub[:50], "...")

# 3) 用 paramiko 装到 VM
c = connect()
run(c, "mkdir -p ~/.ssh && chmod 700 ~/.ssh")
run(c, f"grep -qF '{pub}' ~/.ssh/authorized_keys 2>/dev/null || echo '{pub}' >> ~/.ssh/authorized_keys")
run(c, "chmod 600 ~/.ssh/authorized_keys && wc -l < ~/.ssh/authorized_keys")
c.close()

# 4) 测 ssh
r = subprocess.run(["ssh", "-i", key, "-o", "StrictHostKeyChecking=no", "-o", "BatchMode=yes",
                    "azzr@192.168.1.55", "echo SSH_OK; nproc; which valgrind"], capture_output=True, text=True)
print("ssh:", r.stdout.strip(), r.stderr.strip()[:200])
