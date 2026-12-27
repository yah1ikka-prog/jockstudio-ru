"""code_raw.py Тип.Метод — сырые байты IL метода (чтобы увидеть точный опкод сравнения)."""
import os, struct, sys
import dnfile
import catalog

path = os.path.join(catalog.GAME, "Managed", "JockStudio.Scripts.dll")
pe = dnfile.dnPE(path); data = open(path, "rb").read()
for t in pe.net.mdtables.TypeDef.rows:
    for m in t.MethodList:
        full = f"{t.TypeName}.{m.row.Name}"
        if full in sys.argv[1:] and m.row.Rva:
            off = pe.get_offset_from_rva(m.row.Rva)
            b = data[off]
            if b & 3 == 2:
                size = b >> 2; code = data[off + 1: off + 1 + size]
            else:
                size = struct.unpack_from("<I", data, off + 4)[0]; code = data[off + 12: off + 12 + size]
            print(full, size, "параметров:", len(list(m.row.ParamList)))
            print(" ".join(f"{x:02x}" for x in code))
