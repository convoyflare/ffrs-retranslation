"""Print a compact view of a UAssetGUI DataTable JSON: one block per row, nested properties indented.

Usage: python uasset_json_summary.py <table.json> [max depth]
"""
import json
import sys


def short(prop):
    """Readable scalar value of a UAssetAPI property, or None for containers."""
    v = prop.get("Value")
    t = prop.get("$type", "").split(",")[0].rsplit(".", 1)[-1]
    if isinstance(v, list):
        return None
    if t == "TextPropertyData":
        return f"Text(table={prop.get('TableId')}, key={v}, history={prop.get('HistoryType')})"
    if t == "SoftObjectPropertyData":
        return f"Soft({v.get('AssetPath', {}).get('AssetName') if isinstance(v, dict) else v})"
    if isinstance(v, dict):
        return json.dumps(v)[:120]
    return repr(v)


def walk(props, depth, max_depth):
    for p in props:
        t = p.get("$type", "").split(",")[0].rsplit(".", 1)[-1].replace("PropertyData", "")
        s = short(p)
        extra = f" struct={p.get('StructType')}" if p.get("StructType") else ""
        print("  " * depth + f"{p.get('Name')} [{t}{extra}] " + (s if s is not None else ""))
        if s is None and depth < max_depth and isinstance(p.get("Value"), list):
            walk(p["Value"], depth + 1, max_depth)


def main(path, max_depth):
    data = json.load(open(path, encoding="utf-8"))
    for exp in data["Exports"]:
        table = exp.get("Table")
        if not table:
            continue
        for row in table["Data"]:
            print(f"== row {row.get('Name')}")
            walk(row["Value"], 1, max_depth)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3)
