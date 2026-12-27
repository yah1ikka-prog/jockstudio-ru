"""code_il.py Тип.Метод [...] — что вызывает и какие поля читает метод игры (грубый разбор IL по опкодам)."""
import os, struct, sys
import dnfile
import catalog

path = os.path.join(catalog.GAME, "Managed", "JockStudio.Scripts.dll")
pe = dnfile.dnPE(path); data = open(path, "rb").read(); md = pe.net.mdtables
us = pe.net.user_strings
heap = us.__data__ if hasattr(us, "__data__") else bytes(us.data)


def ustr(off):
    b = heap[off]
    if b & 0x80 == 0:
        n, h = b, 1
    elif b & 0xC0 == 0x80:
        n, h = ((b & 0x3F) << 8) | heap[off + 1], 2
    else:
        n, h = ((b & 0x1F) << 24) | (heap[off + 1] << 16) | (heap[off + 2] << 8) | heap[off + 3], 4
    return heap[off + h:off + h + n - 1].decode("utf-16-le", "replace")


owner = {}
for t in md.TypeDef.rows:
    for m in t.MethodList:
        owner[m.row_index] = str(t.TypeName)
fowner = {}
for t in md.TypeDef.rows:
    for f in t.FieldList:
        fowner[f.row_index] = str(t.TypeName)


def name(tok):
    tab, rid = tok >> 24, tok & 0xFFFFFF
    try:
        if tab == 0x06:
            return f"{owner.get(rid, '?')}.{md.MethodDef.rows[rid - 1].Name}"
        if tab == 0x04:
            return f"поле {fowner.get(rid, '?')}.{md.Field.rows[rid - 1].Name}"
        if tab == 0x0A:
            r = md.MemberRef.rows[rid - 1]
            cls = r.Class.row
            cn = getattr(cls, "TypeName", None) or getattr(cls, "Name", "?")
            return f"{cn}.{r.Name}"
        if tab == 0x2B:
            r = md.MethodSpec.rows[rid - 1]
            m = r.Method.row
            cls = getattr(m, "Class", None)
            cn = (getattr(cls.row, "TypeName", "") if cls is not None else owner.get(m.row_index, "?"))
            return f"{cn}.{m.Name}<>"
        if tab == 0x70:
            return "строка " + repr(ustr(rid))
    except Exception as e:
        return None
    return None


OPS = {0x28: "call", 0x6F: "callvirt", 0x7B: "ldfld", 0x7E: "ldsfld", 0x72: "ldstr", 0x73: "newobj", 0x7D: "stfld"}
want = [a for a in sys.argv[1:] if not a.startswith("@")]
callers = [a[1:] for a in sys.argv[1:] if a.startswith("@")]   # @Имя — кто вызывает метод / трогает поле с таким именем
for idx, m in enumerate(md.MethodDef.rows, 1):
    full = f"{owner.get(idx, '?')}.{m.Name}"
    if callers and m.Rva:
        off = pe.get_offset_from_rva(m.Rva); h = data[off]
        if h & 3 == 2:
            size, start = h >> 2, off + 1
        else:
            flags, _, size = struct.unpack_from("<HHI", data, off); start = off + ((flags >> 12) * 4)
        code = data[start:start + size]
        p = 0; found = set()
        while p + 5 <= len(code):
            if code[p] in OPS:
                tok = struct.unpack_from("<I", code, p + 1)[0]
                if tok >> 24 in (0x06, 0x04, 0x0A, 0x2B) and 0 < (tok & 0xFFFFFF) < 200000:
                    n = name(tok)
                    if n and any(c in n for c in callers):
                        found.add(f"{OPS[code[p]]} {n}")
            p += 1
        if found:
            print(f"{full}: " + "; ".join(sorted(found)))
    if not any(w == full or (w.endswith("*") and full.startswith(w[:-1])) for w in want) or not m.Rva:
        continue
    off = pe.get_offset_from_rva(m.Rva); h = data[off]
    if h & 3 == 2:
        size, start = h >> 2, off + 1
    else:
        flags, _, size = struct.unpack_from("<HHI", data, off); start = off + ((flags >> 12) * 4)
    code = data[start:start + size]
    print(f"== {full} ({size} байт)")
    p = 0
    while p + 5 <= len(code):
        op = code[p]
        if op in OPS:
            tok = struct.unpack_from("<I", code, p + 1)[0]
            if tok >> 24 in (0x06, 0x04, 0x0A, 0x2B, 0x70) and 0 < (tok & 0xFFFFFF) < 200000:
                n = name(tok)
                if n:
                    print(f"  {p:04x} {OPS[op]:<8} {n}"); p += 5; continue
        p += 1
