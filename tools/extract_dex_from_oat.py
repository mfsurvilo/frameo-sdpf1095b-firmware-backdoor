"""Carve embedded dex files out of an Android OAT/ELF file by magic + header file_size."""
import sys, struct
data = open(sys.argv[1], 'rb').read(); outp = sys.argv[2]; n = 0; i = 0
while True:
    i = data.find(b'dex\n03', i)
    if i < 0: break
    size = struct.unpack_from('<I', data, i + 32)[0]
    if 0x70 < size <= len(data) - i:
        open(f"{outp}_{n}.dex", 'wb').write(data[i:i+size]); print(f"dex @0x{i:x} size {size}"); n += 1; i += size
    else: i += 4
