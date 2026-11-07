"""Exact check of the full-retranslation StringTable mod (counts only). Adapted from st_verify_exact.py.

Checks EVERY table the build patched (derived the same way as tools\\ffrs_build_st_mod.py: every namespace in
translations.json + translations_*.json that has a legacy StringTable asset), not a fixed list:
  1. copies st_mod\\zz_FFRS_Retranslation_P.* next to the base global container in st_verify\\paks and converts the
     mod back with `retoc to-legacy` into st_verify\\out (old output is removed first)
  2. every expected table is present in the converted mod, and nothing else is
  3. UAssetGUI-reads each converted table: identical to the patched JSON (round trip), TableNamespace = original + suffix
  4. every translated key equals the merged translations; every untranslated key equals the official English (by
     original namespace + key) when that exists and isn't Japanese, otherwise the original source string

Usage: python -I st_verify_full.py
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\FF Pixel Remaster Fix")
sys.path.insert(0, str(ROOT / "tools"))
import ffrs_locres as L  # noqa: E402
import ffrs_build_st_mod as B  # noqa: E402

WORK = ROOT / "work" / "ffrs" / "loc"
V = WORK / "st_verify"
UAG = ROOT / "tools" / "ffrs" / "UAssetGUI" / "UAssetGUI.exe"
RETOC = ROOT / "tools" / "ffrs" / "retoc" / "retoc.exe"
SUFFIX = B.NS_SUFFIX
JAPANESE = re.compile("[\u3040-\u30ff\u4e00-\u9fff]")

tl = {}
for path in [WORK / "translations.json", *sorted(WORK.glob("translations_*.json"))]:
    tl.update(json.load(open(path, encoding="utf-8")))
nsmap = B.namespace_map()
expected = {}
for k in tl:
    ns = k.split("|", 1)[0]
    if ns in nsmap:
        expected[nsmap[ns]] = ns
_, official = L.read(WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game" / "en" / "Game.locres")

# 1. convert the mod back
for f in (WORK / "st_mod").glob("zz_FFRS_Retranslation_P.*"):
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

# 3./4.
tables = identical = ns_ok = 0
tr_ok = tr_bad = fill_ok = fill_bad = keep_ok = keep_bad = key_missing = 0
for rel in sorted(set(expected) & found):
    f = V / "out" / rel
    out_json = V / "json" / rel.with_suffix(".json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(UAG), "tojson", str(f), str(out_json), "VER_UE5_6", "FFRS"], check=True, timeout=180)
    back = json.load(open(out_json, encoding="utf-8"))["Exports"][0]["Table"]
    patched = json.load(open(WORK / "st_json" / rel.with_suffix(".json"), encoding="utf-8"))["Exports"][0]["Table"]
    orig_json = V / "orig" / rel.with_suffix(".json")
    if not orig_json.exists():
        orig_json.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(UAG), "tojson", str(WORK / "legacy" / rel), str(orig_json), "VER_UE5_6", "FFRS"],
                       check=True, timeout=180)
    orig = json.load(open(orig_json, encoding="utf-8"))["Exports"][0]["Table"]
    tables += 1
    identical += back == patched
    ns = orig["TableNamespace"]
    ns_ok += back["TableNamespace"] == ns + SUFFIX and ns == expected[rel]
    back_map = dict(map(tuple, back["Value"]))
    en = official.get(ns, {})
    for k, v in orig["Value"]:
        if k not in back_map:
            key_missing += 1
            continue
        got = back_map[k]
        want = tl.get(f"{ns}|{k}")
        if want is not None:
            tr_ok += got == want
            tr_bad += got != want
        elif k in en and not JAPANESE.search(en[k][1]):
            fill_ok += got == en[k][1]
            fill_bad += got != en[k][1]
        else:
            keep_ok += got == v
            keep_bad += got != v
translated_in_tables = sum(1 for k in tl if k.split("|", 1)[0] in nsmap)
print(f"tables checked: {tables}; identical to patched JSON: {identical}; suffixed namespace: {ns_ok}")
print(f"translated correct: {tr_ok}, wrong: {tr_bad} (merged translations in StringTable namespaces: {translated_in_tables}); "
      f"filled with official English correct: {fill_ok}, wrong: {fill_bad}; kept as original correct: {keep_ok}, "
      f"wrong: {keep_bad}; keys missing after round trip: {key_missing}")
