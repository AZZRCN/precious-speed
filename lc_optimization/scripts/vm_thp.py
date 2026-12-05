import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run
c = connect(); R="/home/azzr/lc"
for cmd in ["cat /sys/kernel/mm/transparent_hugepage/enabled",
            "cat /sys/kernel/mm/transparent_hugepage/defrag",
            "grep -i huge /proc/meminfo | head -5",
            "cat /sys/kernel/mm/transparent_hugepage/shmem_enabled 2>/dev/null || true"]:
    print("$", cmd); print(run(c, cmd)[1])
c.close()
