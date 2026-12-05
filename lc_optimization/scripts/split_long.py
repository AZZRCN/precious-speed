import collections
lines = open('cases/small_00.in', 'rb').read().split(b'\n')
T = int(lines[0])
body = lines[1:1 + T]
long_ = [l for l in body if len(l) >= 32]
short_ = [l for l in body if len(l) < 32]
assert len(long_) + len(short_) == T, (len(long_), len(short_), T)
for name, arr in [('long32', long_), ('short32', short_)]:
    with open('/tmp/%s.in' % name, 'wb') as f:
        f.write(str(len(arr)).encode() + b'\n')
        f.write(b'\n'.join(arr) + b'\n')
print('long', len(long_), 'short', len(short_))
