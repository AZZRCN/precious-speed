import paramiko
for u in ["azzr","AZZR","Azzr"]:
    for p in ["1234","1234 "]:
        c = paramiko.SSHClient(); c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            c.connect("192.168.1.55", username=u, password=p, timeout=10, banner_timeout=10, auth_timeout=10,
                      look_for_keys=False, allow_agent=False)
            print("OK", u, repr(p)); c.close(); raise SystemExit
        except SystemExit: raise
        except Exception as e:
            print("fail", u, repr(p), type(e).__name__)
