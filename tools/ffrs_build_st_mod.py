"""Build the FFRS retranslation as an IoStore mod that rewrites the StringTable source strings.

Why: a replacement Game.locres in a legacy .pak was never read by the game, and changing only the source strings
didn't help either (this game keeps showing the locres translation even when the source string changes). So each
patched table gets a new TableNamespace (original + NS_SUFFIX). The official en Game.locres is keyed by
(namespace, key), so nothing matches any more and the game shows the table's own source strings. Dialogue refers
to tables by asset path + key, so references still resolve.

Steps (all under work\\ffrs\\loc):
  1. map each translated namespace (translations.json keys are "ns|key") to its legacy table in legacy\\ (from
     `retoc to-legacy`); the table's namespace is the first "ST_" string in its .uexp
  2. UAssetGUI tojson -> rename TableNamespace; translated keys get our English; every other key gets the official
     English from the en Game.locres (by the ORIGINAL namespace + key) unless that is missing or still Japanese
     -> fromjson into st_patched\\<same relative path>
  3. retoc to-zen --version UE5_6 st_patched st_mod\\zz_FFRS_Retranslation_P.utoc

Usage: python ffrs_build_st_mod.py                          (main mod, as before)
       python ffrs_build_st_mod.py --variant official-names  (optional variant: official English ability names; the
              overlay from ffrs_official_names_overlay.py is applied on top of the translations, intermediates go to
              variant_official_names\\, the mod to st_mod_official_names\\ with the same file names)
       python ffrs_build_st_mod.py --variant story-only  (optional variant: only the story/dialogue tables listed in
              variant_story_only\\story_tables.json are built, with the overlay from ffrs_story_only_overlay.py;
              every other table stays stock and is not in the container; mod in st_mod_story_only\\, same file names)
       --overlay FILE / --stage DIR / --out DIR / --tables FILE set these individually (a non-default --stage is
              emptied first; --tables is a JSON list of the namespaces to build, default: all translated ones)
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ffrs_locres as L  # noqa: E402
import ffrs_stringtable as st  # noqa: E402

NS_SUFFIX = "_FFRSRT"
JAPANESE = re.compile("[぀-ヿ一-鿿]")

ROOT = Path(__file__).parent.parent
WORK = ROOT / "work" / "ffrs" / "loc"
UAG = ROOT / "tools" / "ffrs" / "UAssetGUI" / "UAssetGUI.exe"
RETOC = ROOT / "tools" / "ffrs" / "retoc" / "retoc.exe"


def namespace_map():
    out = {}
    for f in (WORK / "legacy").rglob("ST_*.uexp"):
        if "L10N" in f.parts:
            continue
        ns = next((s for s in st.fstrings(f.read_bytes()) if s.startswith("ST_")), None)
        if ns:
            out[ns] = f.with_suffix(".uasset").relative_to(WORK / "legacy")
    return out


def uag(*args):
    r = subprocess.run([str(UAG), *map(str, args)], capture_output=True, timeout=180)
    if r.returncode != 0:
        sys.exit(f"UAssetGUI failed: {args}")


VARIANTS = {
    "official-names": dict(overlay=WORK / "variant_official_names" / "overlay.json",
                           stage=WORK / "variant_official_names", out=WORK / "st_mod_official_names"),
    "story-only": dict(overlay=WORK / "variant_story_only" / "overlay.json",
                       tables=WORK / "variant_story_only" / "story_tables.json",
                       stage=WORK / "variant_story_only", out=WORK / "st_mod_story_only"),
}


def parse_args(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=sorted(VARIANTS))
    ap.add_argument("--overlay", type=Path, help="JSON {ns|key: text} applied on top of the translations")
    ap.add_argument("--stage", type=Path, help="folder for st_json\\ and st_patched\\ (default: work\\ffrs\\loc)")
    ap.add_argument("--out", type=Path, help="mod output folder (default: work\\ffrs\\loc\\st_mod)")
    ap.add_argument("--tables", type=Path, help="JSON list of the namespaces to build (default: all translated ones)")
    a = ap.parse_args(argv)
    v = VARIANTS.get(a.variant, {})
    a.overlay = a.overlay or v.get("overlay")
    a.stage = a.stage or v.get("stage") or WORK
    a.out = a.out or v.get("out") or WORK / "st_mod"
    a.tables = a.tables or v.get("tables")
    return a


def main():
    args = parse_args()
    stage = args.stage
    if stage.resolve() != WORK.resolve():
        for d in (stage / "st_json", stage / "st_patched"):
            if d.exists():
                shutil.rmtree(d)
    # translations.json (pilot + chapter 3) plus one translations_<part>.json per parallel work part
    tl = {}
    for path in [WORK / "translations.json", *sorted(WORK.glob("translations_*.json"))]:
        tl.update(json.load(open(path, encoding="utf-8")))
    if args.overlay:
        overlay = json.load(open(args.overlay, encoding="utf-8"))
        unknown = [k for k in overlay if k not in tl]
        if unknown:
            sys.exit(f"overlay has {len(unknown)} keys that are not in the translations")
        tl.update(overlay)
        print(f"overlay applied: {len(overlay)} entries from {args.overlay}")
    by_ns = {}
    for k, text in tl.items():
        ns, key = k.split("|", 1)
        by_ns.setdefault(ns, {})[key] = text
    if args.tables:
        keep = set(json.load(open(args.tables, encoding="utf-8")))
        by_ns = {ns: keys for ns, keys in by_ns.items() if ns in keep}
        print(f"table list applied: {len(by_ns)} of {len(keep)} listed namespaces have translations")
    nsmap = namespace_map()
    _, official = L.read(WORK / "locres" / "base" / "FFRS" / "Content" / "Localization" / "Game" / "en" / "Game.locres")
    tables = entries = filled = stayed_japanese = kept_other = 0
    no_table, no_key = [], 0
    for ns, keys in sorted(by_ns.items()):
        rel = nsmap.get(ns)
        if rel is None:
            no_table.append((ns, len(keys)))
            continue
        src = WORK / "legacy" / rel
        js = stage / "st_json" / rel.with_suffix(".json")
        js.parent.mkdir(parents=True, exist_ok=True)
        uag("tojson", src, js, "VER_UE5_6", "FFRS")
        data = json.load(open(js, encoding="utf-8"))
        table = data["Exports"][0]["Table"]
        if table["TableNamespace"] != ns:
            sys.exit(f"namespace mismatch for {rel}")
        table["TableNamespace"] = ns + NS_SUFFIX
        en = official.get(ns, {})
        found = 0
        for pair in table["Value"]:
            if pair[0] in keys:
                pair[1] = keys[pair[0]]
                found += 1
                continue
            off = en.get(pair[0])
            if off is not None and not JAPANESE.search(off[1]):
                pair[1] = off[1]
                filled += 1
            elif JAPANESE.search(pair[1] or ""):
                stayed_japanese += 1
            else:
                kept_other += 1
        no_key += len(keys) - found
        json.dump(data, open(js, "w", encoding="utf-8"), ensure_ascii=False)
        dst = stage / "st_patched" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        uag("fromjson", js, dst, "FFRS")
        tables += 1
        entries += found
    print(f"tables patched: {tables}, entries patched: {entries}, translated keys not present in their table: {no_key}")
    print(f"untranslated entries filled with official English: {filled}; left Japanese (no English available): "
          f"{stayed_japanese}; left as-is (not Japanese, no official entry): {kept_other}")
    print(f"namespaces with no StringTable asset (locres-only, skipped): {len(no_table)} covering "
          f"{sum(n for _, n in no_table)} entries")
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(RETOC), "to-zen", "--version", "UE5_6", str(stage / "st_patched"),
                        str(out / "zz_FFRS_Retranslation_P.utoc")], capture_output=True, text=True)
    print(r.stdout[-400:], r.stderr[-400:])
    for f in sorted(out.iterdir()):
        print(f.name, f.stat().st_size)


if __name__ == "__main__":
    main()
