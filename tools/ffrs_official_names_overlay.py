"""Make the overlay for the optional "official ability & item names" variant of the FFRS retranslation.

The variant keeps the official English names of abilities, skills, commands and items (consumables, equipment, key
items, artifacts), so players can use guides and wikis. Everything else stays our retranslation.
It does not edit translations.json / translations_*.json; it writes an overlay that ffrs_build_st_mod.py applies on
top of them with `--variant official-names` (output: work\\ffrs\\loc\\st_mod_official_names).

Overlay contents (work\\ffrs\\loc\\variant_official_names\\overlay.json, {"ns|key": text}):
  1. the ability name tables (NAME_NS) and the item name tables (ITEM_NS): every key whose official English is usable
     (exists, not Japanese, not a "[TEMP]" placeholder) gets the official English; otherwise it keeps our translation,
     so no Japanese appears. Item-use skills (ST_SkillName keys whose official name is an item name) get the official
     name like every other skill, so battle labels match the inventory.
     Item tables also have article/plural keys (<base>_sg, _pl, _det_sg, _det_pl). Our translation gives them the
     base name (our message templates are written for it), so in the variant they get the variant's base-key text.
     Character names restored to the Japanese in the main translation (RESTORED_CHAR_NAMES) stay ours inside
     official names.
  2. consistency: in every other translated line (except the excluded name-type tables in EXCLUDE_NS), where our line
     contains one of our ability/item names and the official line for the same key contains the matching official
     name, ours is replaced by the official name. Matching is whole-word and case-sensitive, longest names first,
     without overlaps. Skipped: one of our names mapped to several official names, one official name mapped to several
     of ours (except our skill and item names of the same item-use skill), official names that are not usable, the
     pairs in SKIP_PAIR_KEYS (by source key), and item names that are ordinary words (ordinary_item_names()).
     For item names the official line may also use the official _sg/_pl form of the name. The article before a
     substituted name is fixed (a/an, quoted "The"/"the"); a curly apostrophe in an official name becomes a straight
     one unless our line already uses curly ones.

Stats go to variant_official_names\\overlay_stats.json (counts only).
Usage: python ffrs_official_names_overlay.py
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ffrs_locres as L  # noqa: E402

ROOT = Path(__file__).parent.parent
WORK = ROOT / "work" / "ffrs" / "loc"
OUT = WORK / "variant_official_names"
JAPANESE = re.compile("[぀-ヿ一-鿿]")

NAME_NS = ["ST_SkillName", "ST_CommandSkillName", "ST_PassiveSkillName", "ST_MasterSkillName"]
# item-name tables the player sees: consumables, equipment (weapons/armor/accessories), key items, artifacts.
# Visions (ST_VisionName) are character names, not items, and stay ours.
ITEM_NS = ["ST_ConsumablesName", "ST_EquipmentName", "ST_ValuableName", "ST_ArtifactName"]
ALL_NAME_NS = set(NAME_NS) | set(ITEM_NS)
VARIANT_KEY = re.compile(r"^(.+?)_(det_pl|det_sg|pl|sg)$")
# tables that stay our translation: the skill filter names, and name-type tables whose entries only coincide with an
# ability or item name (a character name, a vision, a chapter title and its achievement title, a music track title)
EXCLUDE_NS = ALL_NAME_NS | {"ST_SkillFilterName", "ST_CharaName", "ST_VisionName", "ST_ChapterTitle", "ST_ATC_Title",
                            "ST_SOUNDPLAYER_NAME"}
# name pairs not substituted anywhere (given by the name table key they come from):
#   CommandSkillName10 - the official name is a plural menu label; our name is also used as the general system term
#   SkillName402080    - the name doubles as a chapter title, which stays our translation
SKIP_PAIR_KEYS = {"ST_CommandSkillName|CommandSkillName10", "ST_SkillName|SkillName402080"}
# character names the main translation restores to the Japanese (v1.2). The variant changes ability and item names
# only, so an official name that contains the localized character name gets our character name instead (whole word,
# only when our own text for that key uses our character name).
RESTORED_CHAR_NAMES = {"Terra": "Tina"}
# grammar follow-ups after a substitution (key: (old, new)), applied only when the line was changed and contains old:
#   a plural item name of ours became a singular official name
LINE_FIXES = {"ST_SubEv_C03_TreatmentGirl_11|SubEv_C03_TreatmentGirl_11_003": ("They're called", "It's called")}


def word_re(s, flags=0):
    return re.compile(r"(?<![A-Za-z0-9'\-])" + re.escape(s) + r"(?![A-Za-z0-9\-])", flags)


def usable(o):
    return o is not None and o.strip() != "" and not JAPANESE.search(o) and "[TEMP]" not in o


def base_key(ns, key):
    """item tables: the base key of an article/plural key, else None"""
    if ns not in ITEM_NS:
        return None
    m = VARIANT_KEY.match(key)
    return m.group(1) if m else None


def restore_chars(ours, o):
    for loc_name, our_name in RESTORED_CHAR_NAMES.items():
        if word_re(our_name).search(ours) and word_re(loc_name).search(o):
            o = word_re(loc_name).sub(our_name, o)
    return o


def name_value(k, tl, en):
    """the variant's text for a name-table key (ability or item table): (text, kind)"""
    ns, key = k.split("|", 1)
    b = base_key(ns, key)
    src = f"{ns}|{b}" if b and f"{ns}|{b}" in tl else k
    v = en.get(ns, {}).get(src.split("|", 1)[1])
    o = v[1] if v else None
    if not usable(o):
        return tl[k], "kept ours"
    return restore_chars(tl[src], o), "official"


def ordinary_item_names(tl, names):
    """our item names that are ordinary words: a single word whose lower-case form is used as a word in our text"""
    words = Counter()
    for k, text in tl.items():
        if k.split("|", 1)[0] not in ALL_NAME_NS:
            words.update(re.findall(r"[a-z]+", text))
    return {n for n in names if re.fullmatch(r"[A-Z][a-z]+", n) and words[n.lower()] > 0}


def main():
    tl = {}
    for path in [WORK / "translations.json", *sorted(WORK.glob("translations_*.json"))]:
        tl.update(json.load(open(path, encoding="utf-8")))
    _, en = L.read(WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game" / "en" / "Game.locres")

    def official(k):
        ns, key = k.split("|", 1)
        v = en.get(ns, {}).get(key)
        return v[1] if v else None

    stats = Counter()
    overlay = {}
    # 1. name tables -> official English
    ours2off, off2ours = defaultdict(set), defaultdict(set)
    item_names = set()  # our item names (base keys)
    off_forms = defaultdict(set)  # official name -> spellings the official lines may use
    skip_names = {tl[k] for k in SKIP_PAIR_KEYS if k in tl}
    official_item_names = {}  # official item name -> our item name (base keys with usable official)
    for k, text in tl.items():
        ns, key = k.split("|", 1)
        if ns not in ALL_NAME_NS:
            continue
        tag = "item" if ns in ITEM_NS else "ability"
        new, kind = name_value(k, tl, en)
        is_variant = base_key(ns, key) is not None
        if kind == "kept ours":
            stats[f"{tag} name keys kept ours (official missing, Japanese or placeholder)"] += 1
            continue
        if new != text:
            overlay[k] = new
            stats[f"{tag} name keys set to official"] += 1
        else:
            stats[f"{tag} name keys already identical"] += 1
        if new != official(k) and not is_variant:
            stats[f"{tag} name keys: restored character name kept"] += 1
        if is_variant or new == text or not text.strip() or text in skip_names:
            continue
        ours2off[text].add(new)
        off2ours[new].add(text)
        off_forms[new].add(official(k))
        if tag == "item":
            item_names.add(text)
            official_item_names[new] = text
            for suf in ("sg", "pl"):
                v = en.get(ns, {}).get(f"{key}_{suf}")
                if v and usable(v[1]):
                    off_forms[new].add(restore_chars(text, v[1]))
                    off_forms[new].add(v[1])

    # item-use skills: our skill name and our item name both map to the same official name; that is one thing
    # (the skill uses the item), so it does not count as ambiguous
    same_thing = {}
    for on, ours in off2ours.items():
        if len(ours) == 2 and on in official_item_names and official_item_names[on] in ours:
            same_thing[on] = True
            stats["item-use pairs (skill + item name -> one official name)"] += 1
    ordinary = ordinary_item_names(tl, item_names)
    stats["item names skipped as ordinary words"] = len(ordinary)

    # 2. consistency substitutions in other lines
    names = sorted(ours2off, key=len, reverse=True)
    rx = {n: word_re(n) for n in names}
    rx_off = {}
    for k, text in tl.items():
        if k.split("|", 1)[0] in EXCLUDE_NS:
            continue
        o = official(k)
        if not o:
            continue
        taken, hits = [], []
        for n in names:
            for m in rx[n].finditer(text):
                if any(m.start() < e and s < m.end() for s, e in taken):
                    continue
                taken.append((m.start(), m.end()))
                hits.append((m.start(), m.end(), n))
        if not hits:
            continue
        stats["lines containing one of our names"] += 1
        subs = []
        for s, e, n in hits:
            if n in ordinary:
                stats["hits skipped: ordinary-word item name"] += 1
                continue
            if len(ours2off[n]) > 1:
                stats["hits skipped: our name -> several official"] += 1
                continue
            on = next(iter(ours2off[n]))
            if len(off2ours[on]) > 1 and on not in same_thing:
                stats["hits skipped: official name -> several of ours"] += 1
                continue
            if on not in rx_off:
                rx_off[on] = [word_re(f) for f in sorted(off_forms[on] | {on})]
            if not any(r.search(o) for r in rx_off[on]):
                stats["hits skipped: official line lacks the official name"] += 1
                continue
            subs.append((s, e, on, n))
        if not subs:
            continue
        new = text
        for s, e, on, n in sorted(subs, reverse=True):
            # our line says "The <name>" in quotes where the official name has no article, or "the <name>" where
            # the official name starts with a possessive ("the X's Y" is wrong)
            if new[:s].endswith('"The ') and not on.startswith("The "):
                s -= 4
            elif new[:s].endswith('"the ') and re.match(r"\S+['’]s\b", on):
                s -= 4
            else:
                # a/an before the name
                m = re.search(r"(?<![A-Za-z])([Aa]n?) $", new[:s])
                if m:
                    want = "an" if on[0] in "AEIOUaeiou" else "a"
                    have = m.group(1).lower()
                    if have != want and (n[0] in "AEIOUaeiou") != (on[0] in "AEIOUaeiou"):
                        art = want.capitalize() if m.group(1)[0] == "A" else want
                        new = new[:m.start(1)] + art + new[m.end(1):]
                        d = len(art) - len(m.group(1))
                        s, e = s + d, e + d
                        stats["articles fixed (a/an)"] += 1
            # our lines use straight apostrophes
            ins = on if "’" in text else on.replace("’", "'")
            new = new[:s] + ins + new[e:]
        if new != text and k in LINE_FIXES and LINE_FIXES[k][0] in new:
            new = new.replace(*LINE_FIXES[k], 1)
            stats["grammar follow-up fixes"] += 1
        if new != text:
            overlay[k] = new
            stats["lines changed by consistency pass"] += 1
            stats["substitutions"] += len(subs)
            stats["substitutions: item names"] += sum(1 for *_, n in subs if n in item_names)
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(overlay, open(OUT / "overlay.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    stats["overlay entries"] = len(overlay)
    json.dump(dict(stats), open(OUT / "overlay_stats.json", "w", encoding="utf-8"), indent=1)
    for k, v in stats.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
