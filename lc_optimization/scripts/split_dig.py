lines = open('cases/small_00.in', 'rb').read().split(b'\n')
T = int(lines[0])
body = lines[1:1 + T]
g16, g17 = [], []
for l in body:
    p = l.split(b' ')
    la = len(p[0].lstrip(b'-'))
    lb = len(p[1].lstrip(b'-'))
    (g17 if max(la, lb) > 16 else g16).append(l)
for name, arr in [('d16', g16), ('d1718', g17)]:
    with open('/tmp/%s.in' % name, 'wb') as f:
        f.write(str(len(arr)).encode() + b'\n')
        f.write(b'\n'.join(arr) + b'\n')
print('<=16 digits', len(g16), ' 17-18 digits', len(g17))
