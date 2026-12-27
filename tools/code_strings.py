"""code_strings.py [dll] — где в коде игры используются строковые константы из полей-названий.

Читает work\\names_check.json (значения с флагом D), находит в JockStudio.Scripts.dll методы,
которые загружают эти строки (ldstr), и печатает: строка -> Класс.Метод.
"""
import json, os, struct, sys
from collections import defaultdict
import dnfile
import catalog
from catalog import ROOT

dll = sys.argv[1] if len(sys.argv) > 1 else "JockStudio.Scripts.dll"
path = os.path.join(catalog.GAME, "Managed", dll)
pe = dnfile.dnPE(path)
data = open(path, "rb").read()
md = pe.net.mdtables

# куча #US: смещение -> строка
us = pe.net.user_strings
want = {v for v, o in json.load(open(os.path.join(ROOT, "work", "names_check.json"), encoding="utf-8")).items() if dll in o["D"]}
extra = [a for a in sys.argv[2:]]
want |= set(extra)
heap = us.__data__ if hasattr(us, "__data__") else us.get_bytes() if hasattr(us, "get_bytes") else bytes(us.data)
offs = {}
i = 1
while i < len(heap):
    b = heap[i]
    if b & 0x80 == 0:
        n, h = b, 1
    elif b & 0xC0 == 0x80:
        n, h = ((b & 0x3F) << 8) | heap[i + 1], 2
    else:
        n, h = ((b & 0x1F) << 24) | (heap[i + 1] << 16) | (heap[i + 2] << 8) | heap[i + 3], 4
    if n == 0:
        i += h; continue
    s = heap[i + h:i + h + n - 1].decode("utf-16-le", "replace")
    if s in want:
        offs[i] = s
    i += h + n
print("строк найдено в куче:", len(offs), "из", len(want))

# методы: тип -> методы
types = md.TypeDef.rows
methods = md.MethodDef.rows
owner = {}
for t in types:
    for m in t.MethodList:
        owner[m.row_index] = str(t.TypeName)
uses = defaultdict(set)
for idx, m in enumerate(methods, 1):
    rva = m.Rva
    if not rva:
        continue
    off = pe.get_offset_from_rva(rva)
    h = data[off]
    if h & 3 == 2:
        size, start = h >> 2, off + 1
    else:
        flags, _, size = struct.unpack_from("<HHI", data, off)
        start = off + ((flags >> 12) * 4)
    code = data[start:start + size]
    p = code.find(b"\x72")
    while p != -1 and p + 5 <= len(code):
        tok = struct.unpack_from("<I", code, p + 1)[0]
        if tok >> 24 == 0x70 and (tok & 0xFFFFFF) in offs:
            uses[offs[tok & 0xFFFFFF]].add(f"{owner.get(idx, '?')}.{m.Name}")
        p = code.find(b"\x72", p + 1)
by_method = defaultdict(list)
for s, ms in uses.items():
    for mm in ms:
        by_method[mm].append(s)
for mm, ss in sorted(by_method.items()):
    print(f"{mm}: " + " ¦ ".join(sorted(ss))[:400])
print("без найденного использования:", sorted(set(offs.values()) - set(uses)))
