r"""Translation workflow for the FFRS retranslation.

Work dir layout (work\ffrs\loc): pilot_work.json (list of {ns, key, ja, group}), translations.json ({"ns|key": text}).

  python ffrs_tl.py view <first> <count>          print entries (newlines shown as U+23CE) with translation status
  python ffrs_tl.py add <batch.tsv>               merge "index<TAB>English" lines (U+23CE = line break) into translations.json
  python ffrs_tl.py check                         validate line breaks and {placeholders} against the Japanese
  python ffrs_tl.py build <out.pak>               write en Game.locres (official English + translations) and pack it

This file is kept pure ASCII (non-ASCII characters are written as escapes) so shell edits can't corrupt it.
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ffrs_locres as L  # noqa: E402
import ffrs_pakwrite as W  # noqa: E402

WORK = Path(__file__).parent.parent / "work" / "ffrs" / "loc"
BASE_EN = WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game" / "en" / "Game.locres"
NL = "⏎"
JAPANESE = re.compile("[぀-ヿ一-鿿]")


def load():
    # FFRS_PART=<name> selects a parallel work part (work_<name>.json / translations_<name>.json);
    # unset means the original pilot files.
    part = os.environ.get("FFRS_PART")
    work = json.load(open(WORK / (f"work_{part}.json" if part else "pilot_work.json"), encoding="utf-8"))
    tpath = WORK / (f"translations_{part}.json" if part else "translations.json")
    tl = json.load(open(tpath, encoding="utf-8")) if tpath.exists() else {}
    return work, tl, tpath


def view(first, count):
    work, tl, _ = load()
    for i in range(first, min(first + count, len(work))):
        e = work[i]
        done = "*" if f"{e['ns']}|{e['key']}" in tl else " "
        print(f"{i}{done}\t{e['ns']}\t{e['ja'].replace(chr(10), NL)}")


def add(batch):
    work, tl, tpath = load()
    n = 0
    for line in open(batch, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip():
            continue
        idx, text = line.split("\t", 1)
        e = work[int(idx)]
        tl[f"{e['ns']}|{e['key']}"] = text.replace(NL, "\n")
        n += 1
    json.dump(tl, open(tpath, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"added {n}; total {len(tl)}/{len(work)}")


def problems():
    work, tl, _ = load()
    out = []
    for i, e in enumerate(work):
        t = tl.get(f"{e['ns']}|{e['key']}")
        if t is None:
            continue
        if NL in t:
            out.append((i, "unconverted line-break marker"))
        if e["ja"].count("\n") != t.count("\n"):
            out.append((i, f"line breaks {e['ja'].count(chr(10))} vs {t.count(chr(10))}"))
        if sorted(re.findall(r"\{[^}]+\}", e["ja"])) != sorted(re.findall(r"\{[^}]+\}", t)):
            out.append((i, "placeholders differ"))
        if JAPANESE.search(t):
            out.append((i, "Japanese left in translation"))
    return out


def check():
    work, tl, _ = load()
    p = problems()
    for i, msg in p:
        print(i, msg)
    print(f"{len(tl)}/{len(work)} translated, {len(p)} problem(s)")


def build(out_pak):
    work, tl, _ = load()
    if problems():
        sys.exit("fix problems first (run check)")
    version, namespaces = L.read_full(BASE_EN)
    changed = 0
    for ns, _, keys in namespaces:
        for k in keys:
            t = tl.get(f"{ns}|{k[0]}")
            if t is not None:
                k[3] = t
                changed += 1
    root = WORK / "pak_root"
    dst = root / "FFRS" / "Content" / "Localization" / "Game" / "en" / "Game.locres"
    dst.parent.mkdir(parents=True, exist_ok=True)
    L.write_full(dst, version, namespaces)
    W.build(out_pak, root)
    print(f"{changed} entries replaced")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1]
    if cmd == "view":
        view(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "add":
        add(sys.argv[2])
    elif cmd == "check":
        check()
    elif cmd == "build":
        build(sys.argv[2])
