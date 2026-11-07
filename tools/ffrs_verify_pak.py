"""Verify a retranslation pak: extract its Game.locres and compare against translations.json and the official English.

Usage: python ffrs_verify_pak.py <pak> <oo2core dll> <extract dir>
Checks every entry: translated keys must carry the translation, every other key must match the official English
byte for byte, and the namespace/key sets must be identical. Prints counts only (no text).
"""
import ctypes
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ffrs_locres as L  # noqa: E402
import ffrs_pak as P  # noqa: E402

WORK = Path(__file__).parent.parent / "work" / "ffrs" / "loc"
NAME = "FFRS/Content/Localization/Game/en/Game.locres"


def main(pak_path, dll, out_dir):
    pak = P.Pak(pak_path)
    print("files in pak:", list(pak.files))
    oodle = ctypes.WinDLL(dll)
    data = pak.read(NAME, oodle)
    dst = Path(out_dir) / "Game.locres"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    _, mod = L.read(dst)
    _, official = L.read(WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game" / "en" / "Game.locres")
    tl = json.load(open(WORK / "translations.json", encoding="utf-8"))
    same_keys = {(n, k) for n in mod for k in mod[n]} == {(n, k) for n in official for k in official[n]}
    translated_ok = translated_bad = untouched_ok = untouched_bad = hash_bad = 0
    for ns, keys in official.items():
        for k, (h, text) in keys.items():
            mh, mt = mod[ns][k]
            if mh != h:
                hash_bad += 1
            t = tl.get(f"{ns}|{k}")
            if t is not None:
                if mt == t:
                    translated_ok += 1
                else:
                    translated_bad += 1
            elif mt == text:
                untouched_ok += 1
            else:
                untouched_bad += 1
    print(f"same namespace/key set: {same_keys}")
    print(f"translated entries correct: {translated_ok}, wrong: {translated_bad}")
    print(f"untouched entries matching official English: {untouched_ok}, differing: {untouched_bad}")
    print(f"source-hash mismatches: {hash_bad}")
    print(f"translations not found in locres: {sum(1 for key in tl if key.split('|', 1)[0] not in mod or key.split('|', 1)[1] not in mod[key.split('|', 1)[0]])}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
