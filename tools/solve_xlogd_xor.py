"""Recover the repeating XOR key used for xlogd's Base64 strings by per-column frequency analysis
across all encoded strings in the dex string table, then decode them all."""
import base64, re, struct, sys, string
dex = open(sys.argv[1], 'rb').read()
n, off = struct.unpack_from('<II', dex, 0x38)
def uleb(p):
    r = s = 0
    while True:
        b = dex[p]; p += 1; r |= (b & 0x7f) << s; s += 7
        if b < 0x80: return r, p
strs = []
for i in range(n):
    so = struct.unpack_from('<I', dex, off + 4 * i)[0]; _, p = uleb(so); strs.append(dex[p:dex.index(b'\0', p)])
enc = sorted(set(s for s in strs if re.fullmatch(rb'[A-Za-z0-9+/]{4,}={0,2}', s) and len(s) % 4 == 0))
cts = []
for e in enc:
    try: cts.append((e, base64.b64decode(e)))
    except Exception: pass
good = set((string.ascii_letters + string.digits + './_:-$;[ ').encode())
key = []
for col in range(max(len(c) for _, c in cts)):
    col_bytes = [c[col] for _, c in cts if len(c) > col]
    if len(col_bytes) < 3: break
    k = max(range(256), key=lambda k: sum(((b ^ k) in good) + ((b ^ k) in string.ascii_lowercase.encode()) for b in col_bytes))
    key.append(k)
key = bytes(key)
# find shortest period
for L in range(1, len(key)):
    if all(key[i] == key[i % L] for i in range(min(len(key), 40))): key = key[:L]; break
print("key:", key)
for e, c in cts:
    print(e.decode(), "->", bytes(x ^ key[i % len(key)] for i, x in enumerate(c)).decode('latin1'))
# Exact key confirmed from known plaintexts (com.android.server.am.*, android.bluetooth.*):
KEY = b'sijifniwu9nwnfl'
