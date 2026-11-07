"""Read and write Unreal Engine .locres files (versions 2 and 3, as used by UE 5.x).

Layout: magic GUID, version byte, int64 offset of the string array, uint32 entry count, then namespaces
(uint32 hash, FString name, uint32 key count, keys: uint32 hash, FString key, uint32 source hash, int32 string index),
then the string array (int32 count, FStrings; version 3 adds an int32 ref count after each string).

As a library: read(path) -> (version, {namespace: {key: (source_hash, text)}}), write(path, entries, version).
As a script: python ffrs_locres.py <file.locres> [namespace substring]   (prints namespace, key, text as JSON lines)
"""
import io
import json
import struct
import sys

MAGIC = bytes.fromhex("0E147475674A03FC4A15909DC3377F1B")


def _fstr(f):
    n = struct.unpack("<i", f.read(4))[0]
    if n == 0:
        return ""
    if n < 0:
        return f.read(-2 * n).decode("utf-16-le")[:-1]
    return f.read(n).decode("latin-1")[:-1]


def _wfstr(f, s):
    if s == "":
        f.write(struct.pack("<i", 0))
    elif all(ord(c) < 128 for c in s):
        b = s.encode("ascii") + b"\0"
        f.write(struct.pack("<i", len(b)) + b)
    else:
        b = s.encode("utf-16-le") + b"\0\0"
        f.write(struct.pack("<i", -(len(b) // 2)) + b)


def read(path):
    f = io.BytesIO(open(path, "rb").read())
    if f.read(16) != MAGIC:
        raise ValueError("not a versioned locres")
    version = f.read(1)[0]
    str_off = struct.unpack("<q", f.read(8))[0]
    here = f.tell()
    f.seek(str_off)
    strings = []
    for _ in range(struct.unpack("<i", f.read(4))[0]):
        strings.append(_fstr(f))
        if version >= 3:
            f.read(4)  # ref count
    f.seek(here)
    if version >= 2:
        f.read(4)  # entry count
    entries = {}
    for _ in range(struct.unpack("<I", f.read(4))[0]):
        if version >= 2:
            f.read(4)
        ns = _fstr(f)
        keys = entries.setdefault(ns, {})
        for _ in range(struct.unpack("<I", f.read(4))[0]):
            if version >= 2:
                f.read(4)
            key = _fstr(f)
            src_hash, idx = struct.unpack("<Ii", f.read(8))
            keys[key] = (src_hash, strings[idx])
    return version, entries


def read_full(path):
    """Like read(), but keeps every hash so an edited file can be written back exactly:
    returns (version, [(namespace, ns_hash, [[key, key_hash, source_hash, text], ...]), ...])."""
    f = io.BytesIO(open(path, "rb").read())
    if f.read(16) != MAGIC:
        raise ValueError("not a versioned locres")
    version = f.read(1)[0]
    str_off = struct.unpack("<q", f.read(8))[0]
    here = f.tell()
    f.seek(str_off)
    strings = []
    for _ in range(struct.unpack("<i", f.read(4))[0]):
        strings.append(_fstr(f))
        if version >= 3:
            f.read(4)
    f.seek(here)
    if version >= 2:
        f.read(4)
    out = []
    for _ in range(struct.unpack("<I", f.read(4))[0]):
        ns_hash = struct.unpack("<I", f.read(4))[0]
        ns = _fstr(f)
        keys = []
        for _ in range(struct.unpack("<I", f.read(4))[0]):
            key_hash = struct.unpack("<I", f.read(4))[0]
            key = _fstr(f)
            src_hash, idx = struct.unpack("<Ii", f.read(8))
            keys.append([key, key_hash, src_hash, strings[idx]])
        out.append((ns, ns_hash, keys))
    return version, out


def write_full(path, version, namespaces):
    """Write the structure returned by read_full (texts may be edited; hashes are reused)."""
    strings, index, refs = [], {}, {}
    body = io.BytesIO()
    body.write(struct.pack("<I", sum(len(k) for _, _, k in namespaces)))
    body.write(struct.pack("<I", len(namespaces)))
    for ns, ns_hash, keys in namespaces:
        body.write(struct.pack("<I", ns_hash))
        _wfstr(body, ns)
        body.write(struct.pack("<I", len(keys)))
        for key, key_hash, src_hash, text in keys:
            body.write(struct.pack("<I", key_hash))
            _wfstr(body, key)
            if text not in index:
                index[text] = len(strings)
                strings.append(text)
            refs[text] = refs.get(text, 0) + 1
            body.write(struct.pack("<Ii", src_hash, index[text]))
    head = MAGIC + bytes([version])
    out = io.BytesIO()
    out.write(head + struct.pack("<q", len(head) + 8 + body.tell()) + body.getvalue())
    out.write(struct.pack("<i", len(strings)))
    for s in strings:
        _wfstr(out, s)
        if version >= 3:
            out.write(struct.pack("<i", refs[s]))
    open(path, "wb").write(out.getvalue())


def _cityhash_utf16(s):
    """UE's key hash for locres v2+: CityHash64 of the UTF-16 string, folded to 32 bits."""
    from cityhash import CityHash64  # pip install cityhash
    h = CityHash64(s.encode("utf-16-le"))
    return (h & 0xFFFFFFFF) + ((h >> 32) * 23) & 0xFFFFFFFF


def write(path, entries, version=3):
    strings, index = [], {}
    body = io.BytesIO()
    count = sum(len(k) for k in entries.values())
    body.write(struct.pack("<I", count))
    body.write(struct.pack("<I", len(entries)))
    for ns, keys in entries.items():
        body.write(struct.pack("<I", _cityhash_utf16(ns)))
        _wfstr(body, ns)
        body.write(struct.pack("<I", len(keys)))
        for key, (src_hash, text) in keys.items():
            body.write(struct.pack("<I", _cityhash_utf16(key)))
            _wfstr(body, key)
            if text not in index:
                index[text] = len(strings)
                strings.append(text)
            body.write(struct.pack("<Ii", src_hash, index[text]))
    refs = {}
    for keys in entries.values():
        for _, (_, text) in keys.items():
            refs[text] = refs.get(text, 0) + 1
    head = MAGIC + bytes([version])
    str_off = len(head) + 8 + body.tell()
    out = io.BytesIO()
    out.write(head + struct.pack("<q", str_off) + body.getvalue())
    out.write(struct.pack("<i", len(strings)))
    for s in strings:
        _wfstr(out, s)
        if version >= 3:
            out.write(struct.pack("<i", refs[s]))
    open(path, "wb").write(out.getvalue())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    version, entries = read(sys.argv[1])
    needle = sys.argv[2] if len(sys.argv) > 2 else None
    for ns, keys in entries.items():
        if needle and needle not in ns:
            continue
        for key, (h, text) in keys.items():
            print(json.dumps({"ns": ns, "key": key, "text": text}, ensure_ascii=False))
