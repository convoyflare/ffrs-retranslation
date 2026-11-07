"""Exact check of the optional "official ability names" variant mod (counts only). Adapted from st_verify_full.py.

  1. copies st_mod_official_names\\zz_FFRS_Retranslation_P.* next to the base global container in
     st_verify_official_names\\paks and converts the mod back with `retoc to-legacy` (old output removed first)
  2. the same set of tables as the main mod is present, and nothing else
  3. each converted table: identical to the variant's patched JSON (round trip), TableNamespace = original + suffix,
     same key count as the original table
  4. the 4 name tables: every key equals the official English where that exists and isn't Japanese, otherwise our
     translation (or the original source string for untranslated keys); item-use skills (official name = the
     official name of one consumable item) equal OUR name for that item; a restored character name
     (overlay RESTORED_CHAR_NAMES) stays ours inside the official name
     all other tables: translated keys equal our translation with the overlay applied; untranslated keys equal the
     official English (or the original source string), exactly as in the main build
  5. 0 Japanese characters in any converted table
  6. overlay lines outside the name tables keep the markup tokens and line breaks of our translation

Usage: python -I st_verify_official_names.py
"""
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\FF Pixel Remaster Fix")
sys.path.insert(0, str(ROOT / "tools"))
import ffrs_locres as L  # noqa: E402
import ffrs_build_st_mod as B  # noqa: E402
import ffrs_official_names_overlay as O  # noqa: E402

WORK = ROOT / "work" / "ffrs" / "loc"
STAGE = WORK / "variant_official_names"
MOD = WORK / "st_mod_official_names"
V = WORK / "st_verify_official_names"
UAG = ROOT / "tools" / "ffrs" / "UAssetGUI" / "UAssetGUI.exe"
RETOC = ROOT / "tools" / "ffrs" / "retoc" / "retoc.exe"
SUFFIX = B.NS_SUFFIX
JAPANESE = re.compile("[\u3040-\u30ff\u4e00-\u9fff]")
NAME_NS = {"ST_SkillName", "ST_CommandSkillName", "ST_PassiveSkillName", "ST_MasterSkillName"}
TOKENS = re.compile(r"<[^>]*>|\{[^}]*\}|%[-+ 0#]*\d*(?:\.\d+)?[a-zA-Z]")

tl = {}
for path in [WORK / "translations.json", *sorted(WORK.glob("translations_*.json"))]:
    tl.update(json.load(open(path, encoding="utf-8")))
overlay = json.load(open(STAGE / "overlay.json", encoding="utf-8"))
merged = {**tl, **overlay}
nsmap = B.namespace_map()
expected = {}
for k in tl:
    ns = k.split("|", 1)[0]
    if ns in nsmap:
        expected[nsmap[ns]] = ns
_, official = L.read(WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game" / "en" / "Game.locres")
item_use = O.item_use_keys(tl, official)
print(f"item-use skill keys expected to show our item name: {len(item_use)}")

# 6. overlay sanity
ov_name = sum(1 for k in overlay if k.split("|", 1)[0] in NAME_NS)
ov_other = [k for k in overlay if k.split("|", 1)[0] not in NAME_NS]
tok_bad = sum(1 for k in ov_other if Counter(TOKENS.findall(overlay[k])) != Counter(TOKENS.findall(tl[k]))
              or overlay[k].count("\n") != tl[k].count("\n"))
print(f"overlay: {len(overlay)} entries ({ov_name} name-table, {len(ov_other)} consistency); keys not in translations: "
      f"{sum(1 for k in overlay if k not in tl)}; Japanese in overlay: {sum(1 for v in overlay.values() if JAPANESE.search(v))}; "
      f"consistency lines with changed markup/line breaks: {tok_bad}")

# 1. convert the mod back
(V / "paks").mkdir(parents=True, exist_ok=True)
for name in ("global.ucas", "global.utoc"):
    if not (V / "paks" / name).exists():
        shutil.copy2(WORK / "st_verify" / "paks" / name, V / "paks" / name)
for f in MOD.glob("zz_FFRS_Retranslation_P.*"):
    shutil.copy2(f, V / "paks" / f.name)
for d in (V / "out", V / "json"):
    if d.exists():
        shutil.rmtree(d)
r = subprocess.run([str(RETOC), "to-legacy", "--version", "UE5_6", str(V / "paks"), str(V / "out")],
                   capture_output=True, text=True)
if r.returncode != 0:
    sys.exit("retoc to-legacy failed: " + r.stderr[-400:])

# 2. table set
found = {f.relative_to(V / "out").with_suffix(".uasset") for f in (V / "out").rglob("ST_*.uasset")}
missing = set(expected) - found
extra = found - set(expected)
print(f"expected tables: {len(expected)}; in converted mod: {len(found)}; missing: {len(missing)}; unexpected: {len(extra)}")

# 3.-5.
c = Counter()
for rel in sorted(set(expected) & found):
    f = V / "out" / rel
    out_json = V / "json" / rel.with_suffix(".json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(UAG), "tojson", str(f), str(out_json), "VER_UE5_6", "FFRS"], check=True, timeout=180)
    back = json.load(open(out_json, encoding="utf-8"))["Exports"][0]["Table"]
    patched = json.load(open(STAGE / "st_json" / rel.with_suffix(".json"), encoding="utf-8"))["Exports"][0]["Table"]
    orig_json = WORK / "st_verify" / "orig" / rel.with_suffix(".json")
    if not orig_json.exists():
        orig_json = V / "orig" / rel.with_suffix(".json")
        orig_json.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(UAG), "tojson", str(WORK / "legacy" / rel), str(orig_json), "VER_UE5_6", "FFRS"],
                       check=True, timeout=180)
    orig = json.load(open(orig_json, encoding="utf-8"))["Exports"][0]["Table"]
    c["tables"] += 1
    c["identical to patched JSON"] += back == patched
    ns = orig["TableNamespace"]
    c["suffixed namespace"] += back["TableNamespace"] == ns + SUFFIX and ns == expected[rel]
    c["same key count as original"] += len(back["Value"]) == len(orig["Value"])
    back_map = dict(map(tuple, back["Value"]))
    en = official.get(ns, {})
    is_name = ns in NAME_NS
    for k, v in orig["Value"]:
        if k not in back_map:
            c["keys missing after round trip"] += 1
            continue
        got = back_map[k]
        if JAPANESE.search(got or ""):
            c["Japanese left"] += 1
        off = en[k][1] if k in en and not JAPANESE.search(en[k][1]) else None
        if is_name and f"{ns}|{k}" in item_use:
            want, kind = item_use[f"{ns}|{k}"], "name: item-use = our item name"
        elif is_name:
            want, kind = (off, "name: official") if off is not None else \
                ((tl[f"{ns}|{k}"], "name: ours (no usable official)") if f"{ns}|{k}" in tl else (v, "name: kept"))
            if off is not None:  # restored character names (v1.2) stay ours inside official ability names
                ours_txt = tl.get(f"{ns}|{k}", "")
                for loc_name, our_name in O.RESTORED_CHAR_NAMES.items():
                    if O.word_re(our_name).search(ours_txt) and O.word_re(loc_name).search(want):
                        want = O.word_re(loc_name).sub(our_name, want)
                        kind = "name: official with restored character name"
        elif f"{ns}|{k}" in merged:
            want, kind = merged[f"{ns}|{k}"], ("other: overlay" if f"{ns}|{k}" in overlay else "other: ours")
        elif off is not None:
            want, kind = off, "other: filled official"
        else:
            want, kind = v, "other: kept"
        c[kind + (" ok" if got == want else " WRONG")] += 1
c.setdefault("Japanese left", 0)
for k in sorted(c):
    print(f"{k}: {c[k]}")
