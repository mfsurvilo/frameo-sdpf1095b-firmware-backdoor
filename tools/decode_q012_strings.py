"""Statically decode sdk.m21W(new byte[]{...}) strings in decompiled q012otp source."""
import re, sys
src = open(sys.argv[1], encoding="utf-8").read()
seen = set()
for m in re.finditer(r'm21W\(new byte\[\]\{([-0-9,\s]+)\}\)', src):
    b = [int(x) & 255 for x in m.group(1).split(',') if x.strip()]
    n = len(b) // 2; off = len(b) - n; k = off - n
    out = bytes((b[off + i] ^ b[k + i]) for i in range(n))
    s = out.decode('utf-8', 'replace')
    if s not in seen:
        seen.add(s); print(repr(s))
