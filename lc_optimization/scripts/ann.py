import sys
sys.path.insert(0, r"E:\lc_boost\work")
from vm import connect, run

c = connect()
run(c, "cd /home/azzr/lc && perf annotate -i /tmp/ig.data --stdio --symbol=main > /tmp/ann_main.txt 2>/dev/null")
run(c, "cd /home/azzr/lc && perf annotate -i /tmp/cg.data --stdio --symbol=main > /tmp/annc_main.txt 2>/dev/null")
run(c, "cd /home/azzr/lc && perf annotate -i /tmp/cg.data --stdio --symbol=fft::split_b2 > /tmp/annc_split.txt 2>/dev/null")
c.close()
