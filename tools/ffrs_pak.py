"""Minimal reader for UE5 .pak v11 files (unencrypted, Oodle or uncompressed), e.g. to pull out .locres files.

Usage:
  python ffrs_pak.py <pak> list [substring]
  python ffrs_pak.py <pak> extract <substring> <out dir> <oo2core dll>
"""
import ctypes
import io
import struct
import sys
from pathlib import Path


def fstring(f):
    n = struct.unpack("<i", f.read(4))[0]
    if n == 0:
        return ""
    if n < 0:
        return f.read(-2 * n).decode("utf-16-le").rstrip("\0")
    return f.read(n).decode("utf-8", "replace").rstrip("\0")


class Pak:
    def __init__(self, path):
        self.path = path
        self.f = open(path, "rb")
        self.f.seek(-221, 2)
        footer = self.f.read(221)
        magic = footer.find(b"\xe1\x12\x6f\x5a")
        self.version, self.index_off, self.index_size = struct.unpack_from("<iqq", footer, magic + 4)
        names = footer[magic + 44:magic + 44 + 5 * 32]
        self.methods = [None] + [names[i:i + 32].split(b"\0")[0].decode() for i in range(0, 160, 32)]
        self.f.seek(self.index_off)
        idx = io.BytesIO(self.f.read(self.index_size))
        self.mount = fstring(idx)
        self.num_entries, self.seed = struct.unpack("<iQ", idx.read(12))
        if struct.unpack("<I", idx.read(4))[0]:
            idx.read(8 + 8 + 20)
        if not struct.unpack("<I", idx.read(4))[0]:
            raise ValueError("no full directory index")
        fd_off, fd_size = struct.unpack("<qq", idx.read(16))
        idx.read(20)
        self.encoded = idx.read(struct.unpack("<i", idx.read(4))[0])
        self.f.seek(fd_off)
        fd = io.BytesIO(self.f.read(fd_size))
        self.files = {}
        for _ in range(struct.unpack("<i", fd.read(4))[0]):
            d = fstring(fd)
            for _ in range(struct.unpack("<i", fd.read(4))[0]):
                name = fstring(fd)
                self.files[(d + name).lstrip("/")] = struct.unpack("<i", fd.read(4))[0]

    def entry(self, enc_off):
        if enc_off < 0:
            raise NotImplementedError("non-encoded pak entry")
        b, p = self.encoded, enc_off
        value = struct.unpack_from("<I", b, p)[0]
        p += 4
        if value & 0x3F == 0x3F:
            block_size = struct.unpack_from("<I", b, p)[0]
            p += 4
        else:
            block_size = (value & 0x3F) << 11
        method = (value >> 23) & 0x3F
        if value & (1 << 31):
            offset = struct.unpack_from("<I", b, p)[0]; p += 4
        else:
            offset = struct.unpack_from("<Q", b, p)[0]; p += 8
        if value & (1 << 30):
            usize = struct.unpack_from("<I", b, p)[0]; p += 4
        else:
            usize = struct.unpack_from("<Q", b, p)[0]; p += 8
        if method:
            if value & (1 << 29):
                csize = struct.unpack_from("<I", b, p)[0]; p += 4
            else:
                csize = struct.unpack_from("<Q", b, p)[0]; p += 8
        else:
            csize = usize
        encrypted = (value >> 22) & 1
        nblocks = (value >> 6) & 0xFFFF
        if encrypted:
            raise NotImplementedError("encrypted entry")
        header = 8 + 8 + 8 + 4 + 20 + (4 + 16 * nblocks if method else 0) + 1 + 4
        sizes = []
        if method:
            if nblocks == 1:
                sizes = [csize]
            else:
                for _ in range(nblocks):
                    sizes.append(struct.unpack_from("<I", b, p)[0]); p += 4
        return dict(offset=offset, header=header, usize=usize, csize=csize, method=self.methods[method],
                    block_size=block_size, block_sizes=sizes)

    def read(self, name, oodle=None):
        e = self.entry(self.files[name])
        self.f.seek(e["offset"] + e["header"])
        if not e["method"]:
            return self.f.read(e["usize"])
        if e["method"] != "Oodle":
            raise NotImplementedError(e["method"])
        out, left = bytearray(), e["usize"]
        for cs in e["block_sizes"]:
            comp = self.f.read(cs)
            raw_len = min(e["block_size"], left)
            dst = ctypes.create_string_buffer(raw_len)
            got = oodle.OodleLZ_Decompress(comp, len(comp), dst, raw_len, 1, 0, 0, None, 0, None, None, None, 0, 3)
            if got != raw_len:
                raise RuntimeError(f"Oodle returned {got}, expected {raw_len} for {name}")
            out += dst.raw
            left -= raw_len
        return bytes(out)


def main():
    pak = Pak(sys.argv[1])
    cmd = sys.argv[2]
    needle = sys.argv[3] if len(sys.argv) > 3 else ""
    if cmd == "list":
        for name, off in pak.files.items():
            if needle in name:
                print(name)
    elif cmd == "extract":
        out = Path(sys.argv[4])
        oodle = ctypes.WinDLL(sys.argv[5])
        oodle.OodleLZ_Decompress.restype = ctypes.c_int64
        oodle.OodleLZ_Decompress.argtypes = [ctypes.c_void_p, ctypes.c_int64, ctypes.c_void_p, ctypes.c_int64,
                                             ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
                                             ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int]
        for name in pak.files:
            if needle in name:
                data = pak.read(name, oodle)
                dst = out / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
                print(f"{name}\t{len(data)}")


if __name__ == "__main__":
    main()
