# FFRS retranslation — worker brief

You are translating FINAL FANTASY RESONANCE's Japanese script into English for a fan retranslation mod.
Project root: the folder that holds `work\ffrs\loc` (`Documents\FF Resonance Retranslation`); use paths relative to it. Python: `%USERPROFILE%\miniconda3\python.exe -I`.

## Hard rules
- **No spoilers in anything you report.** The user is mid-playthrough. Your final report contains only counts,
  file names and problems: never Japanese or English lines, plot, or character/boss/enemy/place names.
- **Never touch the game**: don't launch, close or send keys to it, and don't write anything under
  `F:\SteamLibrary\steamapps\common\FINAL FANTASY RESONANCE`.
- Never edit files in `tools\` with PowerShell string replacement (it corrupts non-ASCII). Don't edit tools at all
  unless told to; report problems instead.
- Only write your own part's files: `work\ffrs\loc\batches\<part>_NNN.tsv` and (via the tool)
  `work\ffrs\loc\translations_<part>.json`. Don't edit `glossary.md` (put new terms in
  `work\ffrs\loc\glossary_<part>.md`, one line each: `japanese → English (note)`).

## Workflow (PowerShell; set the part first)
```
$env:FFRS_PART = "<part>"
python -I tools\ffrs_tl.py view <first> <count>      # read entries; ⏎ marks line breaks, * = already translated
python -I tools\ffrs_tl.py add work\ffrs\loc\batches\<part>_NNN.tsv
python -I tools\ffrs_tl.py check                     # must say 0 problem(s) before you continue
```
Batch file format (UTF-8, written with the Write tool): one line per entry, `index<TAB>English`, with the literal
character ⏎ wherever the Japanese has a line break. Same number of line breaks as the Japanese, every
`{EffectNParamM}`-style placeholder kept exactly. View and translate about 150-250 entries per batch. Continue
until `check` reports all entries translated with 0 problems. Entries are in table order, so read ahead for context.

## Translation style (the user's explicit wish)
- **Faithful to the Japanese**: same meaning, tone and speaker personality. Natural English, but no added jokes,
  slang, dialect ("yer", "aye") or flourishes that aren't in the source, and nothing removed or softened.
  Don't consult or imitate the official English.
- No honorifics (-san, -sama); render titles (様 as a title, 殿下, etc.) as Lord/Lady/Your Highness etc.
- …… → "..." ; ！？ → "!?" ; 「」 → double quotes ; ～ stays "~" ; ♪ stays.
- Follow `work\ffrs\loc\glossary.md` for every name and term. Where it has nothing, keep official names that are
  direct renderings of the katakana, otherwise romanize the katakana faithfully; translate descriptive titles literally.
- Recurring style already used: dwarf speech ラリ → ", lali"; ラリホー → "Lali-ho!"; robot speech in katakana → CAPITALS;
  たたかう → "Attack", 特技 → "abilities"; elements Fire/Ice/Lightning/Water/Wind/Earth/Light/Dark;
  威力 → "Power", ブレイク威力 → "Break Power"; star ratings ★☆ unchanged; developer filler like "XXの説明文"
  → "Description of XX".
- Identical Japanese lines get identical English.

## Final report (spoiler-free)
Entries translated, batches written, problems found/fixed, any new glossary terms count, and anything that
blocked you.
