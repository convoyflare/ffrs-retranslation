"""Check the FFRS retranslation for text that overflows the 3-line dialogue box.

The game honors manual line breaks and also word-wraps long lines (proportional font; ~68-70 characters per line
seen in the log screen, the in-scene box may be narrower). A line is counted as overflowing when, after word
wrapping every manual line at WIDTH characters, the entry needs more than LINES visual lines.
Width rules: <...> markup tags count 0, {placeholders} count 10 (a name or number), everything else 1 per character.

Dialogue tables (story/side/character/field/Vision/summon/camp/armament/arena/battle-event/cut-in/bulletin/examine)
are budgeted strictly. Other text (recaps, objectives, descriptions, help, ...) uses different panels; those are only
flagged when ours needs more visual lines than the official English AND is more than 25% longer than it
("flagged", the rule for rewriting). "at risk" narrows that to entries whose extra lines come from word wrapping
(more visual lines than manual lines) and that need more visual lines than any official entry of the same table.
Entries in story tables with 4+ manual lines (as in the Japanese) are scrolling panels and are counted as panels.

Prints counts per table group only (no game text).
Usage: python -I ffrs_check_overflow.py [WIDTH] [--lines 3] [--variant main|story-only] [--list FILE]
  --variant story-only  measure the Story Only output (translations + variant_story_only\\overlay.json, story tables)
  --list FILE           write the flagged keys with their text to FILE (private: contains game text)
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ffrs_locres as L  # noqa: E402
from ffrs_story_only_overlay import story_category  # noqa: E402

ROOT = Path(__file__).parent.parent
WORK = ROOT / "work" / "ffrs" / "loc"
LOC = WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game"
JAPANESE = re.compile("[぀-ヿ一-鿿]")
TAG = re.compile(r"<[^>]*>")
PLACEHOLDER = re.compile(r"\{[^}]*\}")
NOT_DIALOGUE = {"quest objectives", "story/quest recaps", "dialogue choices"}


def group(ns, text=""):
    cat = story_category(ns)
    if cat and cat not in NOT_DIALOGUE:
        if text.count("\n") >= 3:  # 4+ manual lines (as in the Japanese): a scrolling panel, not the 3-line box
            return "panel", "long text in story tables"
        return "dialogue", cat
    if cat:
        return "panel", cat
    if ns.endswith("Description") or "Description" in ns:
        return "panel", "descriptions"
    return "panel", "other text"


def visible(text):
    return PLACEHOLDER.sub("N" * 10, TAG.sub("", text))


def wrap_count(line, width):
    """visual lines for one manual line, greedy word wrap at width (overlong words break hard)"""
    words = line.split(" ")
    lines, cur = 1, 0
    for w in words:
        n = len(w)
        if cur == 0:
            cur = n
        elif cur + 1 + n <= width:
            cur += 1 + n
        else:
            lines += 1
            cur = n
        while cur > width:
            lines += 1
            cur -= width
    return lines


def visual_lines(text, width):
    return sum(wrap_count(ln, width) for ln in visible(text).replace("\r", "").split("\n"))


def load(variant):
    tl = {}
    for path in [WORK / "translations.json", *sorted(WORK.glob("translations_*.json"))]:
        tl.update(json.load(open(path, encoding="utf-8")))
    if variant == "story-only":
        tl.update(json.load(open(WORK / "variant_story_only" / "overlay.json", encoding="utf-8")))
        keep = set(json.load(open(WORK / "variant_story_only" / "story_tables.json", encoding="utf-8")))
        tl = {k: v for k, v in tl.items() if k.split("|", 1)[0] in keep}
    return tl


def table_capacity(en, width):
    """namespace -> most visual lines any official (non-Japanese) entry of that table needs"""
    cap = {}
    for ns, d in en.items():
        vals = [visual_lines(v[1], width) for v in d.values() if v[1] and not JAPANESE.search(v[1])]
        if vals:
            cap[ns] = max(vals)
    return cap


def scan(tl, en, width, max_lines):
    """-> (Counter of (kind, cat, measure), list of flagged (kind, cat, key, text, official))"""
    c, flagged = Counter(), []
    cap = table_capacity(en, width)
    for k, text in tl.items():
        ns, key = k.split("|", 1)
        kind, cat = group(ns, text)
        off = (en.get(ns, {}).get(key) or [None, None])[1]
        if off is not None and JAPANESE.search(off):
            off = None
        n = visual_lines(text, width)
        c[(kind, cat, "entries")] += 1
        if kind == "dialogue":
            if n > max_lines:
                c[(kind, cat, "over")] += 1
                if off is not None and visual_lines(off, width) > max_lines:
                    c[(kind, cat, "official also over")] += 1
                flagged.append((kind, cat, k, text, off))
        else:
            if n > max_lines:
                c[(kind, cat, "over")] += 1
            if off and n > visual_lines(off, width) and len(visible(text)) > 1.25 * len(visible(off)):
                c[(kind, cat, "flagged")] += 1
                risk = n > text.count("\n") + 1 and n > cap.get(ns, 0)
                if risk:
                    c[(kind, cat, "at risk")] += 1
                flagged.append((kind, cat + (" [at risk]" if risk else ""), k, text, off))
    return c, flagged


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("width", nargs="?", type=int, default=62)
    ap.add_argument("--lines", type=int, default=3)
    ap.add_argument("--variant", choices=["main", "story-only"], default="main")
    ap.add_argument("--list", type=Path)
    a = ap.parse_args()
    _, en = L.read(LOC / "en" / "Game.locres")
    tl = load(a.variant)
    c, flagged = scan(tl, en, a.width, a.lines)
    print(f"variant {a.variant}, width {a.width}, max {a.lines} visual lines")
    for kind in ("dialogue", "panel"):
        cats = sorted({cat for (kd, cat, _) in c if kd == kind})
        tot = Counter()
        print(f"[{kind}]" + ("  (over = more than the box holds)" if kind == "dialogue" else
                             "  (flagged = more visual lines than official AND >25% longer; over = more than "
                             f"{a.lines} lines, informational)"))
        for cat in cats:
            row = {m: c[(kind, cat, m)] for m in ("entries", "over", "official also over", "flagged", "at risk")}
            tot.update(row)
            extra = f", official also over {row['official also over']}" if kind == "dialogue" else \
                f", flagged {row['flagged']}, at risk {row['at risk']}"
            print(f"  {cat}: entries {row['entries']}, over {row['over']}{extra}")
        print(f"  TOTAL {kind}: entries {tot['entries']}, over {tot['over']}"
              + (f", flagged {tot['flagged']}, at risk {tot['at risk']}" if kind == "panel" else ""))
    if a.list:
        with open(a.list, "w", encoding="utf-8") as f:
            for kind, cat, k, text, off in flagged:
                f.write(json.dumps(dict(kind=kind, cat=cat, key=k, n=visual_lines(text, a.width), text=text,
                                        official=off), ensure_ascii=False) + "\n")
        print(f"flagged keys written to {a.list} (private)")


if __name__ == "__main__":
    main()
