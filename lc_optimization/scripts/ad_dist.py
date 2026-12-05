import collections
lines = open('cases_ad/small_00.in', 'rb').read().split(b'\n')
T = int(lines[0])
body = lines[1:1 + T]
h = collections.Counter()
linelen = collections.Counter()
neg = 0
resdig = collections.Counter()
for l in body:
    p = l.split(b' ')
    a, b = p[0], p[1]
    la = len(a.lstrip(b'-'))
    lb = len(b.lstrip(b'-'))
    h[(la, lb)] += 1
    linelen[len(l)] += 1
    if a[:1] == b'-' or b[:1] == b'-':
        neg += 1
    v = int(a) + int(b)
    resdig[len(str(abs(v)))] += 1
print('T', T, 'negative lines', neg, '(%.1f%%)' % (100.0 * neg / T))
print('la hist', sorted(collections.Counter(k[0] for k in h.elements()).items()))
print('lb hist', sorted(collections.Counter(k[1] for k in h.elements()).items()))
print('la+lb hist', sorted(collections.Counter(k[0] + k[1] for k in h.elements()).items()))
print('line bytes hist', sorted(linelen.items())[:8], '... max', max(linelen))
print('line bytes >=32:', sum(v for k, v in linelen.items() if k >= 32))
print('result digits hist', sorted(resdig.items()))
