"""Check legacy tables converted back from the mod container against translations.json (counts only)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\FF Pixel Remaster Fix\tools")
import ffrs_stringtable as st  # noqa: E402

WORK = Path(r"C:\Users\<user>\Documents\FF Pixel Remaster Fix\work\ffrs\loc")
tl = json.load(open(WORK / "translations.json", encoding="utf-8"))
ok = bad = untouched_ok = untouched_bad = tables = 0
for f in (WORK / "st_verify" / "out").rglob("ST_*.uexp"):
    tables += 1
    strings = st.fstrings(f.read_bytes())
    ns = next(s for s in strings if s.startswith("ST_"))
    table = st.table(str(f))
    orig = st.table(str(WORK / "legacy" / f.relative_to(WORK / "st_verify" / "out")))
    for key, val in orig.items():
        if not key or key not in table:
            continue
        want = tl.get(f"{ns}|{key}")
        if want is not None:
            if table[key] == want:
                ok += 1
            else:
                bad += 1
    for key in orig:
        if f"{ns}|{key}" not in tl and key in table and orig.get(key) is not None:
            if table[key] == orig[key]:
                untouched_ok += 1
            else:
                untouched_bad += 1
print(f"tables checked: {tables}; translated entries matching: {ok}, mismatching: {bad}; "
      f"untranslated pairs unchanged: {untouched_ok}, changed: {untouched_bad}")
