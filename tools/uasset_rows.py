"""Load a UAssetGUI DataTable JSON as plain Python rows: {row name: {field: value}}.

Structs become dicts, arrays lists, maps lists of (key, value), text becomes "table:key" or its literal,
soft object paths their asset name. Import it from other scripts, or run it to dump rows as JSON lines:
  python uasset_rows.py <table.json> [substring filter on the row's JSON]
"""
import json
import sys


def plain(p):
    t = p.get("$type", "").split(",")[0].rsplit(".", 1)[-1]
    v = p.get("Value")
    if t == "TextPropertyData":
        if p.get("HistoryType") == "StringTableEntry":
            return f"{(p.get('TableId') or '').rsplit('.', 1)[-1]}:{v}"
        return p.get("CultureInvariantString") or v
    if t == "SoftObjectPropertyData":
        return (v or {}).get("AssetPath", {}).get("AssetName") if isinstance(v, dict) else v
    if t == "MapPropertyData":
        return [(plain(k), plain(val)) for k, val in v]
    if t in ("ArrayPropertyData", "SetPropertyData"):
        return [plain(x) for x in v]
    if isinstance(v, list):
        return {x["Name"]: plain(x) for x in v}
    return v


def load(path):
    data = json.load(open(path, encoding="utf-8"))
    exp = next(e for e in data["Exports"] if e.get("Table"))
    return {row["Name"]: plain(row) for row in exp["Table"]["Data"]}


if __name__ == "__main__":
    rows = load(sys.argv[1])
    needle = sys.argv[2] if len(sys.argv) > 2 else None
    for name, row in rows.items():
        line = json.dumps({"row": name, **row}, ensure_ascii=False)
        if needle is None or needle in line:
            print(line)
