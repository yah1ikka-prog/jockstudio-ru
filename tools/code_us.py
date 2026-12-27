"""code_us.py <regex> — строковые константы кода игры (JockStudio.Scripts.dll), подходящие под выражение."""
import os, re, sys
import dnfile
import catalog

pe = dnfile.dnPE(os.path.join(catalog.GAME, "Managed", sys.argv[2] if len(sys.argv) > 2 else "JockStudio.Scripts.dll"))
us = pe.net.user_strings
heap = us.__data__ if hasattr(us, "__data__") else bytes(us.data)
pat = re.compile(sys.argv[1])
i = 1; out = []
while i < len(heap):
    b = heap[i]
    if b & 0x80 == 0:
        n, h = b, 1
    elif b & 0xC0 == 0x80:
        n, h = ((b & 0x3F) << 8) | heap[i + 1], 2
    else:
        n, h = ((b & 0x1F) << 24) | (heap[i + 1] << 16) | (heap[i + 2] << 8) | heap[i + 3], 4
    if n:
        s = heap[i + h:i + h + n - 1].decode("utf-16-le", "replace")
        if pat.search(s):
            out.append(s)
    i += h + max(n, 0)
print(len(out)); print(" ¦ ".join(repr(s)[:70] for s in out))
