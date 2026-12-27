"""Разведка: где в catalog.bin лежит CRC бандла."""
import os, struct, sys

GAME = os.environ.get("JOCKSTUDIO_DATA", r"E:\SteamLibrary\steamapps\common\Jock Studio Demo\JockStudio_Data")   # папка JockStudio_Data
cat = open(os.path.join(GAME, "StreamingAssets", "aa", "catalog.bin"), "rb").read()
print("size", len(cat), "head", cat[:64].hex())
crc = struct.pack("<I", 0xE6B4DC82)
pos = []
i = cat.find(crc)
while i >= 0:
    pos.append(i); i = cat.find(crc, i + 1)
print("crc hits", pos)
for p in pos:
    a = max(0, p - 96); b = p + 96
    for o in range(a, b, 16):
        chunk = cat[o:o + 16]
        print(f"{o:08x} {chunk.hex(' ')}  {''.join(chr(c) if 32 <= c < 127 else '.' for c in chunk)}")
    print("u32 around:", [hex(x) for x in struct.unpack_from("<12I", cat, p - 24)])
name = b"61ffdfa2e0da8af995392c1d5fc27de1"
for enc in (name, name.decode().encode("utf-16-le")):
    i = cat.find(enc); hits = []
    while i >= 0 and len(hits) < 10:
        hits.append(i); i = cat.find(enc, i + 1)
    print("name hits", len(enc), hits)
    for h in hits[:3]:
        print("   ", cat[h - 48:h + len(enc) + 48])
