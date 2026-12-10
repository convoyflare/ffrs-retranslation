"""Convert extracted DataTables (work/ffrs/dt_legacy) to UAssetGUI JSON, then flatten rows to {row: {field: value}}.

usage: python -I dt_tojson.py NAME [NAME ...]     (NAME = DataTable file stem, e.g. DT_SkillData)
Writes work/ffrs/dt_json/NAME.json (flattened). Game data: stays out of Git.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGACY = ROOT / "work/ffrs/dt_legacy"
OUT = ROOT / "work/ffrs/dt_json"
UAG = ROOT / "tools/ffrs/UAssetGUI/UAssetGUI.exe"


def flat(prop):
    """A UAssetGUI property object -> plain Python value."""
    t = prop.get("$type", "")
    v = prop.get("Value")
    if "StructPropertyData" in t or "ArrayPropertyData" in t or "SetPropertyData" in t:
        items = v or []
        if "StructPropertyData" in t:
            return {p["Name"]: flat(p) for p in items}
        return [flat(p) for p in items]
    if "MapPropertyData" in t:
        return [[flat(k), flat(val)] for k, val in (v or [])]
    if "TextPropertyData" in t:
        return prop.get("CultureInvariantString") or prop.get("Value")
    if "EnumPropertyData" in t or "BytePropertyData" in t:
        return v if v is not None else prop.get("EnumValue")
    if "ObjectPropertyData" in t or "SoftObject" in t:
        return str(v)
    return v


def convert(name):
    src = next(LEGACY.rglob(f"{name}.uasset"))
    raw = OUT / f"{name}.raw.json"
    OUT.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(UAG), "tojson", str(src), str(raw), "VER_UE5_6", "FFRS"], capture_output=True, text=True)
    if r.returncode != 0 or not raw.exists():
        sys.exit(f"UAssetGUI failed for {name}: {r.stdout}{r.stderr}")
    doc = json.load(open(raw, encoding="utf-8"))
    rows = {}
    for exp in doc["Exports"]:
        table = exp.get("Table")
        if not table:
            continue
        for row in table["Data"]:
            rows[row["Name"]] = {p["Name"]: flat(p) for p in row["Value"]}
    out = OUT / f"{name}.json"
    json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    raw.unlink()
    print(f"{name}: {len(rows)} rows -> {out.name}")


if __name__ == "__main__":
    for n in sys.argv[1:]:
        convert(n)
