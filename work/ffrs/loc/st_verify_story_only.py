"""Exact check of the optional "Story Only" variant mod (counts only). Adapted from st_verify_official_names.py.

  1. copies st_mod_story_only\\zz_FFRS_Retranslation_P.* next to the base global container in
     st_verify_story_only\\paks and converts the mod back with `retoc to-legacy` (old output removed first)
  2. the container holds exactly the story tables (variant_story_only\\story_tables.json that have a StringTable
     asset and translations) and nothing else; every table in it is a story table (0 non-story tables)
  3. each converted table: identical to the variant's patched JSON (round trip), TableNamespace = original + suffix,
     same key count as the original table
  4. translated keys equal our translation with the overlay applied; untranslated keys equal the official English
     (or the original source string), exactly as in the main build
  5. 0 Japanese characters in any converted table
  6. overlay lines keep the markup tokens and line breaks of our translation; overlay keys are all story keys
  7. term consistency re-checked on the converted text (ffrs_story_only_overlay's term list): 0 mismatches

Usage: python -I st_verify_story_only.py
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
import ffrs_story_only_overlay as O  # noqa: E402

WORK = ROOT / "work" / "ffrs" / "loc"
STAGE = WORK / "variant_story_only"
MOD = WORK / "st_mod_story_only"
V = WORK / "st_verify_story_only"
UAG = ROOT / "tools" / "ffrs" / "UAssetGUI" / "UAssetGUI.exe"
RETOC = ROOT / "tools" / "ffrs" / "retoc" / "retoc.exe"
SUFFIX = B.NS_SUFFIX
JAPANESE = re.compile("[\u3040-\u30ff\u4e00-\u9fff]")
TOKENS = re.compile(r"<[^>]*>|\{[^}]*\}|%[-+ 0#]*\d*(?:\.\d+)?[a-zA-Z]")

tl, ja, official = O.load()
overlay = json.load(open(STAGE / "overlay.json", encoding="utf-8"))
story = set(json.load(open(STAGE / "story_tables.json", encoding="utf-8")))
merged = {**tl, **overlay}
nsmap = B.namespace_map()
expected = {}
for k in tl:
    ns = k.split("|", 1)[0]
    if ns in nsmap and ns in story:
        expected[nsmap[ns]] = ns

# 6. overlay sanity
tok_bad = sum(1 for k in overlay if Counter(TOKENS.findall(overlay[k])) != Counter(TOKENS.findall(tl[k]))
              or overlay[k].count("\n") != tl[k].count("\n"))
print(f"overlay: {len(overlay)} entries; keys not in translations: {sum(1 for k in overlay if k not in tl)}; "
      f"keys outside story tables: {sum(1 for k in overlay if k.split('|', 1)[0] not in story)}; "
      f"Japanese in overlay: {sum(1 for v in overlay.values() if JAPANESE.search(v))}; "
      f"lines with changed markup/line breaks: {tok_bad}")
print(f"story table list: {len(story)} namespaces; every listed namespace is a story category: "
      f"{all(O.story_category(ns) for ns in story)}")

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
print(f"expected story tables: {len(expected)}; in converted mod: {len(found)}; missing: {len(missing)}; "
      f"unexpected: {len(extra)}")

# 3.-5., 7.
c = Counter()
terms = O.build_terms(tl, ja, official)
non_story = 0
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
    non_story += O.story_category(ns) is None
    c["suffixed namespace"] += back["TableNamespace"] == ns + SUFFIX and ns == expected[rel]
    c["same key count as original"] += len(back["Value"]) == len(orig["Value"])
    back_map = dict(map(tuple, back["Value"]))
    en = official.get(ns, {})
    for k, v in orig["Value"]:
        if k not in back_map:
            c["keys missing after round trip"] += 1
            continue
        got = back_map[k]
        if JAPANESE.search(got or ""):
            c["Japanese left"] += 1
        off = en[k][1] if k in en and not JAPANESE.search(en[k][1]) else None
        if f"{ns}|{k}" in merged:
            want, kind = merged[f"{ns}|{k}"], ("overlay" if f"{ns}|{k}" in overlay else "ours")
            j = (ja.get(ns, {}).get(k) or [None, ""])[1]
            hits = [t for t in O.ja_hits(j, ns, terms) if t["subs"]]
            c["term mismatches in converted text"] += len(O.check_line(f"{ns}|{k}", got or "", hits))
        elif off is not None:
            want, kind = off, "filled official"
        else:
            want, kind = v, "kept"
        c[kind + (" ok" if got == want else " WRONG")] += 1
c.setdefault("Japanese left", 0)
c.setdefault("term mismatches in converted text", 0)
print(f"non-story tables in the container: {non_story + len(extra)}")
for k in sorted(c):
    print(f"{k}: {c[k]}")
