"""Add an "AA Method" row to FFRS's graphics options menu (UAssetGUI JSON in, JSON out).

The game already has a handler for the gameplay tag Delegate.UI.System.Option.Root.GraphicSetting.AAType but no
menu row uses it. Each menu row names the console variable it controls in `Command`, so the new row is a copy of the
Anti-Aliasing row with Command = r.AntiAliasingMethod, the AAType tag and its own choice table.

Usage: python ffrs_build_aa_menu.py <json dir> <out dir> <choice labels, comma separated> [default index]
  e.g. "Off,FXAA,TAA,MSAA,TSR" (index i is passed to r.AntiAliasingMethod if the handler uses the index directly)
"""
import copy
import json
import sys
from pathlib import Path

DIR = "/Game/Datatable/UI/Option/Root/GraphicSetting/"
CHOICES = "DT_OP_GraphicSetting_AAMethod"
AA_TAG = "Delegate.UI.System.Option.Root.GraphicSetting.AAType"


def get(props, name):
    return next(p for p in props if p["Name"] == name)


def literal(prop, text, key):
    """Turn a TextPropertyData into a Base-history literal (shown as-is in every language)."""
    prop.update({"HistoryType": "Base", "TableId": None, "Namespace": "FFRSMod",
                 "CultureInvariantString": text, "Value": key, "Flags": 0})


def add_names(asset, *names):
    """Add names used by export data. They must sit below NamesReferencedFromExportDataCount: the Zen
    conversion keeps only that many names, so a name appended at the end crashes the game ("Bad name index")."""
    for n in names:
        if n not in asset["NameMap"]:
            asset["NameMap"].insert(asset["NamesReferencedFromExportDataCount"], n)
            asset["NamesReferencedFromExportDataCount"] += 1


def build_choices(rank, labels):
    t = copy.deepcopy(rank)
    old = "DT_OP_GraphicSetting_Rank"
    t["NameMap"] = [n.replace(old, CHOICES) for n in t["NameMap"]]
    t["FolderName"] = DIR + CHOICES
    exp = next(e for e in t["Exports"] if e.get("Table"))
    exp["ObjectName"] = CHOICES
    template = exp["Table"]["Data"][0]
    rows = []
    for i, label in enumerate(labels):
        row = copy.deepcopy(template)
        row["Name"] = "NewRow" if i == 0 else f"NewRow_{i - 1}"
        literal(get(row["Value"], "DisplayText"), label, f"AAMethod_{i}")
        rows.append(row)
    exp["Table"]["Data"] = rows
    return t


def build_menu(menu, default_index):
    m = copy.deepcopy(menu)
    exp = next(e for e in m["Exports"] if e.get("Table"))
    rows = exp["Table"]["Data"]
    aa_pos = next(i for i, r in enumerate(rows) if get(r["Value"], "DisplayText")["Value"] == "AA")
    row = copy.deepcopy(rows[aa_pos])
    row["Name"] = "NewRow_11"
    v = row["Value"]
    literal(get(v, "DisplayText"), "AA Method", "AAMethod_Label")
    literal(get(v, "ItemDescription"), "Choose the anti-aliasing method.", "AAMethod_Desc")
    literal(get(v, "Command"), "r.AntiAliasingMethod", "AAMethod_Command")
    get(get(v, "EntryTag")["Value"], "TagName")["Value"] = AA_TAG
    get(v, "DT_RadioButton")["Value"]["AssetPath"].update({"PackageName": DIR + CHOICES, "AssetName": CHOICES})
    get(v, "DefaultRadioButtonIndex")["Value"] = default_index
    rows.insert(aa_pos + 1, row)
    add_names(m, AA_TAG, DIR + CHOICES, CHOICES)
    return m


def main(src, out, labels, default_index):
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rank = json.load(open(src / "DT_OP_GraphicSetting_Rank.json", encoding="utf-8"))
    menu = json.load(open(src / "DT_OP_GraphicSetting.json", encoding="utf-8"))
    json.dump(build_choices(rank, labels), open(out / f"{CHOICES}.json", "w", encoding="utf-8"), indent=1)
    json.dump(build_menu(menu, default_index), open(out / "DT_OP_GraphicSetting.json", "w", encoding="utf-8"), indent=1)
    print(f"wrote {CHOICES} ({len(labels)} choices: {labels}) and DT_OP_GraphicSetting (+AA Method row)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3].split(","), int(sys.argv[4]) if len(sys.argv) > 4 else 1)
