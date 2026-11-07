# FFRS retranslation — review pass brief

You are reviewing (not re-translating from scratch) part of a finished fan retranslation of FINAL FANTASY RESONANCE.
First read `work\ffrs\loc\WORKER_BRIEF.md`: its hard rules, style rules and tool workflow all still apply
(no spoilers in your report; never touch the game; never edit tools; only write your own part's files).
Also read `work\ffrs\loc\glossary.md` (including its "Integration decisions" section, which overrides earlier
sections) and `work\ffrs\loc\voice_guide.md` (how each character speaks).

## Your files
- Source list: `work\ffrs\loc\work_<part>.json` (or `pilot_work.json` for part "pilot"), entries {ns, key, ja}.
- Translations: `work\ffrs\loc\translations_<part>.json` (or `translations.json` for "pilot"), keys "ns|key".
- To read Japanese and English side by side, write your own small script (as a file, UTF-8 output to a file).
- To change entries, write batch files `work\ffrs\loc\batches\review_<part>_NNN.tsv` (index<TAB>English, ⏎ for line
  breaks, index = position in your source list) and add them with `ffrs_tl.py add` (set `$env:FFRS_PART` to the part;
  leave it unset for "pilot"). Run `ffrs_tl.py check` after each batch: it must stay at 0 problems.

## What to review, in priority order
1. **Accuracy**: mistranslations, wrong speaker meaning, lost negation/irony, wrong subject or object (Japanese omits
   them, so check the scene context), numbers, items, names, things added or dropped. Fix them.
2. **Faithfulness**: anything that drifted into the official-localization style the user dislikes (added slang,
   dialect, jokes, flourishes, modern idioms not in the source, softened or sanitised content). Bring it back to
   what the Japanese says.
3. **Character voice**: each character speaks per `voice_guide.md` across all their lines (pronoun/register
   choices rendered consistently, verbal tics like ", lali" or "kupo" kept).
4. **Naturalness**: stilted or broken English that a careful translator would phrase more naturally without
   changing meaning. Don't rewrite lines that are already correct and natural; this is a review, not a restyle.
5. **Consistency**: names and terms per the glossary; identical Japanese keeps identical English.

Read every entry in your part (in order, so you have scene context). Don't change line-break counts or placeholders.

## Report (spoiler-free)
Entries reviewed, entries changed, broken down by category (accuracy / faithfulness / voice / naturalness /
consistency), how many accuracy fixes you'd call serious (meaning was wrong), and anything you were unsure about
(generic, no names or quotes).
