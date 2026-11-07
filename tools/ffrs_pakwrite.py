"""Write a small uncompressed UE5 .pak (version 11) from loose files, e.g. a replacement Game.locres.

Format checked against FFRS-Windows.pak: path hashes are FNV-1a 64 of the lowercase UTF-16 path with the seed
added to the offset basis; the path-hash index blob is the hash map followed by the (pruned) directory index;
directory names are relative to the mount point and end in "/".

Usage: python ffrs_pakwrite.py <out.pak> <root dir> [mount point, default ../../../]
Every file under <root dir> is stored at its path relative to <root dir> (e.g. FFRS/Content/Localization/...).
"""
import hashlib
import io
import struct
import sys
from pathlib import Path

MAGIC = 0x5A6F12E1
VERSION = 11


def fstr(s):
    if s == "":
        return struct.pack("<i", 0)
    b = s.encode("utf-8") + b"\0"
    return struct.pack("<i", len(b)) + b


def path_hash(path, seed):
    h = (0xCBF29CE484222325 + seed) & 0xFFFFFFFFFFFFFFFF
    for b in path.lower().encode("utf-16-le"):
        h ^= b
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def directory_index(dirs):
    out = io.BytesIO()
    out.write(struct.pack("<i", len(dirs)))
    for d, files in dirs.items():
        out.write(fstr(d))
        out.write(struct.pack("<i", len(files)))
        for name, loc in files:
            out.write(fstr(name) + struct.pack("<i", loc))
    return out.getvalue()


def build(out_path, root, mount="../../../"):
    root = Path(root)
    files = sorted(p for p in root.rglob("*") if p.is_file())
    seed = int.from_bytes(hashlib.sha1(Path(out_path).name.lower().encode()).digest()[:4], "little")
    data = io.BytesIO()
    encoded = io.BytesIO()
    dirs, hashes = {}, []
    for p in files:
        rel = p.relative_to(root).as_posix()
        payload = p.read_bytes()
        offset = data.tell()
        sha = hashlib.sha1(payload).digest()
        # In-file entry header: Offset (0 here), Size, UncompressedSize, CompressionMethodIndex, Hash, Flags, BlockSize
        data.write(struct.pack("<qqqI", 0, len(payload), len(payload), 0) + sha + struct.pack("<BI", 0, 0))
        data.write(payload)
        if offset >= 1 << 32 or len(payload) >= 1 << 32:
            raise ValueError("file too large for this simple writer")
        loc = encoded.tell()
        # Encoded entry: 32-bit offset and size flags, no compression, no blocks
        encoded.write(struct.pack("<III", (1 << 31) | (1 << 30), offset, len(payload)))
        d, name = rel.rsplit("/", 1)
        d += "/"
        dirs.setdefault(d, []).append((name, loc))
        # parent directories exist as (possibly empty) entries, as the engine's own indexes do
        parts = d.split("/")[:-1]
        for i in range(1, len(parts)):
            dirs.setdefault("/".join(parts[:i]) + "/", [])
        hashes.append((path_hash(rel, seed), loc))

    dir_blob = directory_index(dict(sorted(dirs.items())))
    ph = io.BytesIO()
    ph.write(struct.pack("<i", len(hashes)))
    for h, loc in hashes:
        ph.write(struct.pack("<Qi", h, loc))
    ph_blob = ph.getvalue() + dir_blob
    fd_blob = dir_blob

    enc = encoded.getvalue()
    index_off = data.tell()

    def primary(ph_off, fd_off):
        b = io.BytesIO()
        b.write(fstr(mount))
        b.write(struct.pack("<iQ", len(files), seed))
        b.write(struct.pack("<Iqq", 1, ph_off, len(ph_blob)) + hashlib.sha1(ph_blob).digest())
        b.write(struct.pack("<Iqq", 1, fd_off, len(fd_blob)) + hashlib.sha1(fd_blob).digest())
        b.write(struct.pack("<i", len(enc)) + enc)
        b.write(struct.pack("<i", 0))  # no non-encoded entries
        return b.getvalue()

    size = len(primary(0, 0))
    ph_off = index_off + size
    fd_off = ph_off + len(ph_blob)
    prim = primary(ph_off, fd_off)

    footer = (b"\0" * 16 + b"\0" + struct.pack("<IIqq", MAGIC, VERSION, index_off, len(prim))
              + hashlib.sha1(prim).digest() + b"\0" * (5 * 32))
    with open(out_path, "wb") as f:
        f.write(data.getvalue())
        f.write(prim)
        f.write(ph_blob)
        f.write(fd_blob)
        f.write(footer)
    print(f"wrote {out_path}: {len(files)} file(s)")


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "../../../")
