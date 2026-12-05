import paramiko, os, sys, time, posixpath

HOST, USER, PWD = "192.168.1.55", "azzr", "1234"
REMOTE = "/home/azzr/lc"

def connect():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PWD, timeout=30)
    return c

def run(c, cmd, timeout=600, quiet=False):
    stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode(errors="replace")
    err = stderr.read().decode(errors="replace")
    rc = stdout.channel.recv_exit_status()
    if not quiet and (out or err):
        print(out.rstrip())
        if err.strip():
            print("[stderr]", err.rstrip()[:2000])
    return rc, out, err

def put(c, local, remote):
    sftp = c.open_sftp()
    d = posixpath.dirname(remote)
    try: sftp.stat(d)
    except IOError:
        sftp.mkdir(d) if d else None
    t0 = time.time()
    sftp.put(local, remote)
    sftp.close()
    print(f"upload {os.path.basename(local)} -> {remote} ({time.time()-t0:.1f}s)")

if __name__ == "__main__":
    c = connect()
    run(c, f"mkdir -p {REMOTE}/cases {REMOTE}/src {REMOTE}/bin {REMOTE}/out")
    if "--cases" in sys.argv:
        put(c, r"D:\lc_bench\addhex_cases.tgz", f"{REMOTE}/addhex_cases.tgz")
        run(c, f"cd {REMOTE} && tar xzf addhex_cases.tgz -C cases && ls cases | head -3 && ls cases | wc -l")
    for f in sys.argv[1:]:
        if f.startswith("--"): continue
        put(c, f, f"{REMOTE}/src/{os.path.basename(f)}")
    run(c, f"ls -la {REMOTE}/src")
    c.close()
