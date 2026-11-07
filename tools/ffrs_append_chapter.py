"""Append a chapter's event entries to pilot_work.json (existing indices stay valid).

Usage: python ffrs_append_chapter.py <chapter number, e.g. 03>
Takes every ja locres namespace matching ^ST_C<nn>_ or ^ST_SubEv_C<nn>, sorted by namespace then digit-aware key order.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ffrs_locres as L  # noqa: E402

WORK = Path(__file__).parent.parent / "work" / "ffrs" / "loc"
JA = WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game" / "ja" / "Game.locres"


def nkey(k):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", k)]


def main(ch):
    _, ja = L.read(JA)
    path = WORK / "pilot_work.json"
    work = json.load(open(path, encoding="utf-8"))
    have = {(e["ns"], e["key"]) for e in work}
    pat = re.compile(rf"^ST_(C{ch}_|SubEv_C{ch})")
    added = 0
    for ns in sorted(ja):
        if not pat.match(ns):
            continue
        for k in sorted(ja[ns], key=nkey):
            if (ns, k) in have:
                continue
            work.append({"ns": ns, "key": k, "ja": ja[ns][k][1], "group": f"chapter{int(ch)}"})
            added += 1
    json.dump(work, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"appended {added}; total {len(work)}")


if __name__ == "__main__":
    main(sys.argv[1])
