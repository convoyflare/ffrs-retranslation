"""Split all not-yet-translated Japanese entries into parallel work parts for ffrs_tl.py (FFRS_PART=<name>).

Every entry of the ja Game.locres that contains Japanese and isn't already in translations.json or a
translations_*.json is collected. Tables (namespaces) are kept whole and in natural key order. Town chatter
(ST_FEV_*) and everything else are packed separately into parts of roughly equal character count.
Writes work\\ffrs\\loc\\work_<name>.json and prints counts only (no text).

Usage: python ffrs_make_parts.py <chatter parts> <other parts>
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ffrs_locres as L  # noqa: E402

WORK = Path(__file__).parent.parent / "work" / "ffrs" / "loc"
JA = WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game" / "ja" / "Game.locres"
JAPANESE = re.compile("[぀-ヿ一-鿿]")


def natural(k):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", k)]


def pack(tables, n, prefix):
    """Greedy: biggest tables first into the currently smallest part."""
    parts = [[] for _ in range(n)]
    sizes = [0] * n
    for ns, entries, chars in sorted(tables, key=lambda t: -t[2]):
        i = sizes.index(min(sizes))
        parts[i].append((ns, entries))
        sizes[i] += chars
    out = []
    for i, p in enumerate(parts):
        name = f"{prefix}{i + 1}"
        work = []
        for ns, entries in sorted(p):
            work.extend(entries)
        json.dump(work, open(WORK / f"work_{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        out.append((name, len(p), len(work), sizes[i]))
    return out


def main(n_chatter, n_other):
    done = {}
    for path in [WORK / "translations.json", *sorted(WORK.glob("translations_*.json"))]:
        done.update(json.load(open(path, encoding="utf-8")))
    _, ja = L.read(JA)
    chatter, other = [], []
    for ns, keys in ja.items():
        entries = [{"ns": ns, "key": k, "ja": keys[k][1], "group": "rest"}
                   for k in sorted(keys, key=natural)
                   if JAPANESE.search(keys[k][1]) and f"{ns}|{k}" not in done]
        if entries:
            table = (ns, entries, sum(len(e["ja"]) for e in entries))
            (chatter if ns.startswith("ST_FEV_") else other).append(table)
    for name, tables, entries, chars in pack(chatter, n_chatter, "chat") + pack(other, n_other, "main"):
        print(f"{name}: {tables} tables, {entries} entries, {chars} Japanese chars")


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
