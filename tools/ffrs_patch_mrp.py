"""Multiply MRPointRate in FFRS DT_GameDifficultyParam (legacy .uexp from retoc to-legacy).

Row struct GAME_DIFFICULTY_PARAM (/Script/mucha), unversioned, in declaration order:
  difficulty enum (1 byte, omitted when 0), EnemyHpRate, EnemyBreakRate, EnemyAgilityRate,
  DamageTakenRate, DamageGivenRate, ExpRate, MoneyRate, MRPointRate (floats).
Each row: FName (8 bytes), unversioned header 0x1380 (with a 2-byte zero mask) or 0x1300, then values.
MRPointRate is the row's last float.

Usage: python ffrs_patch_mrp.py <in.uexp> <out.uexp> [factor]
"""
import struct
import sys


def main(src: str, dst: str, factor: float) -> None:
    data = bytearray(open(src, "rb").read())
    rows = struct.unpack_from("<i", data, 10)[0]
    pos = 14
    for _ in range(rows):
        pos += 8  # row name
        header = struct.unpack_from("<H", data, pos)[0]
        pos += 2
        if header == 0x1380:
            mask = struct.unpack_from("<H", data, pos)[0]
            pos += 2
            if mask != 0x0001:
                sys.exit(f"unexpected zero mask {mask:#06x} at {pos - 2:#x}")
        elif header == 0x1300:
            pos += 1  # difficulty enum
        else:
            sys.exit(f"unexpected row header {header:#06x} at {pos - 2:#x}")
        floats = list(struct.unpack_from("<8f", data, pos))
        old = floats[7]
        floats[7] = round(old * factor, 4)
        struct.pack_into("<8f", data, pos, *floats)
        print(f"row at {pos:#x}: MRPointRate {old:g} -> {floats[7]:g} (others {[round(f, 2) for f in floats[:7]]})")
        pos += 32
    if data[pos:pos + 4] != b"\xc1\x83\x2a\x9e":
        sys.exit(f"did not end at the package tag ({pos:#x}); layout changed")
    open(dst, "wb").write(data)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 2.0)
