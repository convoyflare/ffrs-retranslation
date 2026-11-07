"""Set Filter=TF_Nearest on FFRS sprite color textures (legacy .uexp from retoc to-legacy).

The cooked Texture2D export uses unversioned properties. For the sprite textures the header is
02 08 02 04 05 02 0F 03 (no zero mask), and the values that follow are:
  off 8  : 1 byte   off 9 : 1 byte   off 10 : 8 bytes   off 18 : LightingGuid (16 bytes)
  off 34 : CompressionSettings   off 35 : Filter   off 36 : LODGroup   off 37 : SRGB
Filter is TF_Nearest=0, TF_Bilinear=1, TF_Trilinear=2, TF_Default=3.

Usage: python ffrs_patch_filter.py <legacy root> <output root>
Only patched files (.uasset + .uexp) are written to the output root.
"""
import collections
import shutil
import sys
from pathlib import Path

HEADER = bytes.fromhex("0208020405020F03")
FILTER_OFF = 35
PIXELS2D = 28


def main(src_root: Path, out_root: Path) -> None:
    stats = collections.Counter()
    skipped = []
    for uexp in sorted((src_root / "FFRS" / "Content" / "Chara").rglob("*_tex.uexp")):
        data = bytearray(uexp.read_bytes())
        rel = uexp.relative_to(src_root)
        if data[:8] != HEADER:
            # Filter omitted (zero) means it is already TF_Nearest
            stats["other header"] += 1
            skipped.append(f"{rel}: header {data[:8].hex(' ')}")
            continue
        filt, group = data[FILTER_OFF], data[FILTER_OFF + 1]
        if group != PIXELS2D:
            stats[f"LODGroup {group}"] += 1
            skipped.append(f"{rel}: LODGroup {group} Filter {filt}")
            continue
        if filt == 0:
            stats["already nearest"] += 1
            continue
        if filt not in (1, 2):
            stats[f"Filter {filt}"] += 1
            skipped.append(f"{rel}: Filter {filt}")
            continue
        data[FILTER_OFF] = 0
        dst = out_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        shutil.copy2(uexp.with_suffix(".uasset"), dst.with_suffix(".uasset"))
        stats[f"patched (was {filt})"] += 1
    for k, v in sorted(stats.items()):
        print(f"{k}: {v}")
    for s in skipped:
        print("  skip", s)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
