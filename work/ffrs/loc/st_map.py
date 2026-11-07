"""Map StringTable namespaces to their legacy asset files and check coverage of translations.json."""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\FF Pixel Remaster Fix\tools")
import ffrs_stringtable as st  # noqa: E402

WORK = Path(r"C:\Users\<user>\Documents\FF Pixel Remaster Fix\work\ffrs\loc")
mapping = {}
for f in (WORK / "legacy").rglob("ST_*.uexp"):
    if "L10N" in f.parts:
        continue
    strings = st.fstrings(f.read_bytes())
    ns = next((s for s in strings if s.startswith("ST_")), None)
    mapping.setdefault(ns, []).append(str(f.relative_to(WORK / "legacy")))
tl = json.load(open(WORK / "translations.json", encoding="utf-8"))
needed = sorted({k.split("|", 1)[0] for k in tl})
missing = [n for n in needed if n not in mapping]
multi = {n: mapping[n] for n in needed if n in mapping and len(mapping[n]) > 1}
name_differs = [(n, mapping[n][0]) for n in needed if n in mapping and Path(mapping[n][0]).stem != n]
print(f"tables found: {len(mapping)}; namespaces needed: {len(needed)}; missing: {len(missing)}; multiple files: {len(multi)}")
print("missing:", missing[:20])
print("namespace differs from file name:", name_differs[:20])
json.dump(mapping, open(WORK / "st_namespace_map.json", "w", encoding="utf-8"), indent=0)
