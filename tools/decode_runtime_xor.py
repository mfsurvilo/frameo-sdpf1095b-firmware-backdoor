"""Decode the XOR(1..5 cycling) obfuscated strings that sit around the xlogd.jar path
in the trojanized libandroid_runtime.so. Prints offset, raw, decoded."""
import sys, re
data = open(sys.argv[1], 'rb').read()
anchor = data.find(b'xlogd.jar'); lo, hi = anchor - 0x1200, anchor + 0x1200
for m in re.finditer(rb'[\x20-\x7e]{4,}', data[lo:hi]):
    s = m.group(); d = bytes(c ^ ((i % 5) + 1) for i, c in enumerate(s)).decode('latin1')
    print(f"0x{lo+m.start():x}  {s.decode():<45}  ->  {d}")
