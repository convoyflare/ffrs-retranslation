"""Exact check of the StringTable mod (counts only).

UAssetGUI-reads every table converted back from the mod container and checks:
  - identical to the patched JSON written by ffrs_build_st_mod.py (round trip)
  - TableNamespace is the original namespace + suffix
  - translated keys equal translations.json
  - untranslated keys equal the official English (by original namespace + key) when that exists and isn't Japanese,
    otherwise the original source string
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\FF Pixel Remaster Fix")
sys.path.insert(0, str(ROOT / "tools"))
import ffrs_locres as L  # noqa: E402

WORK = ROOT / "work" / "ffrs" / "loc"
UAG = ROOT / "tools" / "ffrs" / "UAssetGUI" / "UAssetGUI.exe"
SUFFIX = "_FFRSRT"
JAPANESE = re.compile("[\u3040-\u30ff\u4e00-\u9fff]")
tl = json.load(open(WORK / "translations.json", encoding="utf-8"))
_, official = L.read(WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game" / "en" / "Game.locres")

tables = identical = ns_ok = 0
tr_ok = tr_bad = fill_ok = fill_bad = keep_ok = keep_bad = 0
for f in sorted((WORK / "st_verify" / "out").rglob("ST_*.uasset")):
    rel = f.relative_to(WORK / "st_verify" / "out")
    out_json = WORK / "st_verify" / "json" / rel.with_suffix(".json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(UAG), "tojson", str(f), str(out_json), "VER_UE5_6", "FFRS"], check=True, timeout=180)
    back = json.load(open(out_json, encoding="utf-8"))["Exports"][0]["Table"]
    patched = json.load(open(WORK / "st_json" / rel.with_suffix(".json"), encoding="utf-8"))["Exports"][0]["Table"]
    orig_json = WORK / "st_verify" / "orig" / rel.with_suffix(".json")
    if not orig_json.exists():
        orig_json.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(UAG), "tojson", str(WORK / "legacy" / rel), str(orig_json), "VER_UE5_6", "FFRS"], check=True, timeout=180)
    orig = json.load(open(orig_json, encoding="utf-8"))["Exports"][0]["Table"]
    tables += 1
    identical += back == patched
    ns = orig["TableNamespace"]
    ns_ok += back["TableNamespace"] == ns + SUFFIX
    back_map = dict(map(tuple, back["Value"]))
    en = official.get(ns, {})
    for k, v in orig["Value"]:
        got = back_map.get(k)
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
print(f"tables: {tables}; identical to patched JSON: {identical}; suffixed namespace: {ns_ok}")
print(f"translated correct: {tr_ok}, wrong: {tr_bad}; filled with official English correct: {fill_ok}, wrong: {fill_bad}; "
      f"kept as original correct: {keep_ok}, wrong: {keep_bad}")
