"""Read key/value pairs from a cooked UE5 StringTable (.uexp from retoc to-legacy).

Scans for the table's FString sequence (int32 length, ASCII if positive, UTF-16 if negative) and pairs
each key with the string after it. Usage:
  python ffrs_stringtable.py <table.uexp> [key ...]     (no keys: print everything)
"""
import struct
import sys


def fstrings(data):
    pos, out = 0, []
    while pos + 4 <= len(data):
        n = struct.unpack_from("<i", data, pos)[0]
        if 0 < n < 4096 and pos + 4 + n <= len(data) and data[pos + 3 + n] == 0:
            raw = data[pos + 4:pos + 3 + n]
            if all(32 <= b < 127 or b in (9, 10, 13) for b in raw):
                out.append(raw.decode("ascii"))
                pos += 4 + n
                continue
        if -4096 < n < 0 and pos + 4 - 2 * n <= len(data):
            raw = data[pos + 4:pos + 4 - 2 * n - 2]
            if data[pos + 4 - 2 * n - 2:pos + 4 - 2 * n] == b"\0\0":
                try:
                    out.append(raw.decode("utf-16-le"))
                    pos += 4 - 2 * n
                    continue
                except UnicodeDecodeError:
                    pass
        pos += 1
    return out


def table(path):
    s = fstrings(open(path, "rb").read())
    return {s[i]: s[i + 1] for i in range(len(s) - 1)}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t = table(sys.argv[1])
    keys = sys.argv[2:] or list(t)
    for k in keys:
        print(f"{k}\t{t.get(k)}")
