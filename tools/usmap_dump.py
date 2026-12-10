"""Dump an uncompressed .usmap (Unreal mappings, versions 0-4) as readable structs: name : super / fields.

usage: python -I usmap_dump.py FILE.usmap OUT.txt
"""
import struct
import sys

TYPES = ["ByteProperty", "BoolProperty", "IntProperty", "FloatProperty", "ObjectProperty", "NameProperty",
         "DelegateProperty", "DoubleProperty", "ArrayProperty", "StructProperty", "StrProperty", "TextProperty",
         "InterfaceProperty", "MulticastDelegateProperty", "WeakObjectProperty", "LazyObjectProperty",
         "AssetObjectProperty", "SoftObjectProperty", "UInt64Property", "UInt32Property", "UInt16Property",
         "Int64Property", "Int16Property", "Int8Property", "MapProperty", "SetProperty", "EnumProperty",
         "FieldPathProperty", "OptionalProperty", "Utf8StrProperty", "AnsiStrProperty"]


class R:
    def __init__(self, b):
        self.b, self.o = b, 0

    def u(self, fmt):
        v = struct.unpack_from("<" + fmt, self.b, self.o)
        self.o += struct.calcsize("<" + fmt)
        return v[0]


def main(path, out):
    r = R(open(path, "rb").read())
    assert r.u("H") == 0x30C4, "not a usmap"
    ver = r.u("B")
    if ver >= 1 and r.u("i"):
        r.u("i"); r.u("i"); r.u("I")  # file UE4/UE5 version, licensee (custom versions follow)
        for _ in range(r.u("i")):
            r.o += 20
        r.u("I")
    comp = r.u("B")
    csize, dsize = r.u("I"), r.u("I")
    assert comp == 0 and csize == dsize, "compressed usmap not supported"
    names = []
    for _ in range(r.u("I")):
        n = r.u("H") if ver >= 2 else r.u("B")
        names.append(r.b[r.o:r.o + n].decode("utf-8", "replace"))
        r.o += n
    nm = lambda i: names[i] if i != 0xFFFFFFFF else None  # noqa: E731
    enums = {}
    for _ in range(r.u("I")):
        en = nm(r.u("I"))
        cnt = r.u("H") if ver >= 3 else r.u("B")
        vals = []
        for _ in range(cnt):
            if ver >= 4:
                v = r.u("q"); vals.append(f"{nm(r.u('I'))}={v}")
            else:
                vals.append(nm(r.u("I")))
        enums[en] = vals

    def ptype():
        t = TYPES[r.u("B")]
        if t == "EnumProperty":
            inner = ptype(); return f"Enum<{nm(r.u('I'))}:{inner}>"
        if t == "StructProperty":
            return f"Struct<{nm(r.u('I'))}>"
        if t in ("ArrayProperty", "SetProperty", "OptionalProperty"):
            return f"{t[:-8]}<{ptype()}>"
        if t == "MapProperty":
            k = ptype(); return f"Map<{k},{ptype()}>"
        return t[:-8]

    lines = []
    for _ in range(r.u("I")):
        sn = nm(r.u("I")); sup = nm(r.u("I"))
        r.u("H"); serializable = r.u("H")  # total property count (incl. array dims), then entries stored
        lines.append(f"== {sn} : {sup}")
        for _ in range(serializable):
            r.u("H"); dim = r.u("B"); pn = nm(r.u("I"))
            lines.append(f"    {pn}{'' if dim == 1 else f'[{dim}]'} : {ptype()}")
    lines.append("== ENUMS")
    for en, vals in enums.items():
        lines.append(f"  {en}: {', '.join(vals)}")
    open(out, "w", encoding="utf-8").write("\n".join(lines))
    print(f"version {ver}, {len(names)} names, {len(enums)} enums, structs written to {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
