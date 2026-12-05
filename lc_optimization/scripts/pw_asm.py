
import subprocess, re, collections
out = subprocess.run(["objdump","-d","--no-show-raw-insn","/home/azzr/lc/bin/deliver_dec_v13"],
                     capture_output=True, text=True).stdout.splitlines()
funcs, cur = [], None
for l in out:
    m = re.match(r"^([0-9a-f]+) <(.+)>:$", l)
    if m:
        cur = [m.group(2), []]
        funcs.append(cur)
    elif cur is not None:
        mm = re.match(r"^\s+[0-9a-f]+:\t(.*)$", l)
        if mm: cur[1].append(mm.group(1).strip())
for name, body in funcs:
    if "Pointwise" in name or "pointwise" in name:
        print(f"=== {name[:70]} : {len(body)} instructions ===")
        cnt = collections.Counter(i.split()[0] for i in body)
        for k, v in cnt.most_common(14):
            print(f"   {k:16s} {v}")
        break
