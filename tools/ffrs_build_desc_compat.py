"""Build the "Detailed Description" compatibility add-on for the FFRS retranslation.

What it is: the STOCK (unmodified, original-namespace) StringTable assets for the description tables that another
author's locres-based mod changes, taken from work\\ffrs\\loc\\legacy\\ (the game's own assets, `retoc to-legacy`).
Loaded with higher priority than zz_FFRS_Retranslation_P, these tables get their original TableNamespace back, so the
en Game.locres (from the other mod) applies to them again. The add-on contains no translation text of ours and none
of the other mod's files.

Name: zzz_FFRS_Retranslation_DescCompat_9_P. In UE's FPakPlatformFile::Mount a "_<n>_P" pak gets read order
+100*(n+1) instead of +100, so this container outranks zz_FFRS_Retranslation_P outright (no same-order tie).

Steps: copy the stock .uasset/.uexp(/.ubulk) into work\\ffrs\\loc\\desc_compat_stage, `retoc to-zen --version UE5_6`
into work\\ffrs\\loc\\st_mod_desc_compat\\, then verify: convert the add-on back (next to the base global container
from st_verify\\paks) and compare every file byte-for-byte with the stock legacy file.

Usage: python -I ffrs_build_desc_compat.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work" / "ffrs" / "loc"
RETOC = ROOT / "tools" / "ffrs" / "retoc" / "retoc.exe"
NAME = "zzz_FFRS_Retranslation_DescCompat_9_P"
STRINGS = Path("FFRS/Content/Datatable/Strings")
# namespace -> stock asset (namespace == file name for all three; checked in verify via the .uexp)
TABLES = {
    "ST_ConsumablesDescription": STRINGS / "ST_Item" / "ST_ConsumablesDescription",
    "ST_PassiveSkillDescription": STRINGS / "ST_Skill" / "ST_PassiveSkillDescription",
    "ST_SkillDescription": STRINGS / "ST_Skill" / "ST_SkillDescription",
}
STAGE = WORK / "desc_compat_stage"
OUT = WORK / "st_mod_desc_compat"
VERIFY = WORK / "desc_compat_verify"


def run(*args):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"failed: {args}\n{r.stdout[-400:]}\n{r.stderr[-400:]}")
    return r


def stock_files():
    for ns, rel in TABLES.items():
        files = [p for p in (WORK / "legacy" / rel.parent).glob(rel.name + ".*") if p.stem == rel.name]
        if {p.suffix for p in files} < {".uasset", ".uexp"}:
            sys.exit(f"stock asset missing for {ns}")
        if ns.encode("ascii") not in (WORK / "legacy" / rel).with_suffix(".uexp").read_bytes():
            sys.exit(f"namespace {ns} not found in {rel}.uexp")
        yield from files


def main():
    for d in (STAGE, OUT, VERIFY):
        if d.exists():
            shutil.rmtree(d)
    stock = list(stock_files())
    for f in stock:
        dst = STAGE / f.relative_to(WORK / "legacy")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)
    OUT.mkdir(parents=True)
    run(RETOC, "to-zen", "--version", "UE5_6", STAGE, OUT / f"{NAME}.utoc")
    for f in sorted(OUT.iterdir()):
        print(f.name, f.stat().st_size)

    # verify: convert back and compare with the stock legacy files
    paks = VERIFY / "paks"
    paks.mkdir(parents=True)
    for ext in ("utoc", "ucas"):
        shutil.copy2(WORK / "st_verify" / "paks" / f"global.{ext}", paks)
    for f in OUT.iterdir():
        shutil.copy2(f, paks)
    run(RETOC, "to-legacy", "--version", "UE5_6", paks, VERIFY / "out")
    # scriptobjects.bin is retoc's dump of the global container, not part of the add-on
    got = {p.relative_to(VERIFY / "out") for p in (VERIFY / "out").rglob("*")
           if p.is_file() and p.name != "scriptobjects.bin"}
    want = {f.relative_to(WORK / "legacy") for f in stock}
    if got != want:
        sys.exit(f"file set differs: extra {sorted(map(str, got - want))}, missing {sorted(map(str, want - got))}")
    same = sum((VERIFY / "out" / r).read_bytes() == (WORK / "legacy" / r).read_bytes() for r in sorted(want))
    print(f"verify: {len(got)} files converted back, {same} byte-identical to the stock legacy assets")
    if same != len(want):
        sys.exit("verify FAILED: not byte-identical")


if __name__ == "__main__":
    main()
