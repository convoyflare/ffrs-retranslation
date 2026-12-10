## FINAL FANTASY RESONANCE (separate game, 2026-10-23)
`F:\SteamLibrary\steamapps\common\FINAL FANTASY RESONANCE` (app 3259780, build 24250053). Unreal Engine 5.4+ (IoStore TOC v8),
project `FFRS`. Containers are **not encrypted** but are Oodle-compressed. User config: `%LOCALAPPDATA%\FFRS\Saved\Config\Windows`.
- Characters are SpriteStudio6 sprites with lighting: `pc0010_tex`, `_normal` and `_mreo` textures (also `npc*`, `monster*`).
- `sg.ResolutionQuality` was 0 (automatic screen percentage, so the game upscales from below 4K). Changed it to 100 (backup: `GameUserSettings.ini.bak-2026-10-23`).
- Added `Engine.ini`: ScreenPercentage 100, volumetric fog, motion blur, chromatic aberration and depth of field off; turning AA off is an option.
- Engine is **UE 5.6** (UE4SS). Tools in `tools\ffrs\` (FModel aug-2026, retoc 0.1.5, UE4SS experimental 3.0.1-1181).
- **Sprite filter (read live with UE4SS mod `src\FFRSTexInspect`):** the `*_tex` color textures under `/Game/Chara/` are explicitly
  `TF_Bilinear` (Filter=1), LODGroup Pixels2D (28), TC_EditorIcon (uncompressed BGRA8), no mips. Their `_normal`/`_mreo` and the menu
  portraits are already `TF_Nearest`. Because the filter is explicit, a LODGroup override can't change it.
- **Fix:** `tools\ffrs_patch_filter.py` sets the Filter byte (offset 35 of the legacy `.uexp`, after header `02 08 02 04 05 02 0F 03`) to 0.
  757 of 842 patched; the other 85 were already nearest. Packed with `retoc to-zen --version UE5_6` into
  `Content\Paks\~mods\zz_FFRSNearestSprites_P` (714 MB). Verified in game: all loaded sprites report Filter=0.
- Rebuild after a game update: `retoc to-legacy --version UE5_6 -f _tex <Paks> work\ffrs\legacy`, run the patcher, then `to-zen`.
- Uninstall: `install\uninstall-ffrs-mods.ps1` (`-KeepPak` leaves the mod in and removes only UE4SS).
- Engine 5.6.1. usmap and C++ header dump are in `...\Win64\ue4ss\` (`FFRS-5.6.1-0+UE5-83330635.usmap`, `CXXHeaderDump\`).
- **Sprite rendering (found 2026-10-23):** field/battle sprites use the game's `CPP_MuchaSsPlayerComponent`, drawn with
  `ExternalMaterial` = MID of `/Game/BP/Map/Unit/Material/CharaPBR/M_Ss_Component_PBR` (params `BaseColor`, `SsCellTexture` = `*_tex`,
  `Normal`, `MetallicRoughness`). **That material samples point-filtered regardless of the texture's Filter:** swapping bilinear twins
  (from `ImportFileAsTexture2D` with PNGs from `tools\ffrs-export-png.ps1`) into both params changed nothing on screen. So the filter pak
  most likely doesn't affect field/battle sprites; the smear came from the automatic sub-native resolution + TSR + post effects.
  Dead ends: setting `Texture.Filter` live (resource caches the sampler; `r.MaxAnisotropy` refresh doesn't help), SS6
  `AddCellmapTextureReplacement` (the game doesn't draw through the plugin's per-part MIDs).
- **The game deletes a user `Engine.ini` on exit** (UE5 rewrites Saved config files; found missing after the 1:40 PM exit
  on 2026-10-23). It is now installed read-only. Shareable package: `dist\FFRS-SharperImage.zip` (Engine.ini, Install.bat
  that copies it and sets read-only, Uninstall.bat, README). Not yet verified that read-only survives a game exit.
- **Measured A/B (battle, 4K):** sharp settings raise neighbouring-pixel contrast in the party area from 8.1 to 11.6. That's
  visible zoomed in, subtle at normal size.
- **Anti-aliasing test (field, standing and mid-walk, 2026-10-23):** `r.AntiAliasingMethod=0` vs TSR at 100% gives sprite
  edge contrast 15.1 vs 14.7 standing and 10.6 vs 10.5 walking, with no visible ghosting under TSR. Not worth the jagged 3D, so it stays off.
  Engine.ini survives game exit when read-only (verified). Filter pak, UE4SS and the toggle mod are removed from the game.
- **In-game toggle (removed; was UE4SS Lua mod `src\FFRSSpriteToggle`, F8):** switches the console variables between the original values
  (sg.ResolutionQuality 0, fog, DOF, motion blur, fringe) and the Engine.ini fixes. UE4SS hot reload is on (Ctrl+R).
- `tools\ffrs-drive.ps1` sends keys to the game and captures 4K screenshots (refuses to send keys unless the game is in front).

- **AA method (2026-10-25):** the vanilla graphics menu (`DT_OP_GraphicSetting`) has no AA-method row, only the Anti-Aliasing
  quality (Low–Max). A community "AA Method: Off/FXAA/TAA/TSR" row seen in a screenshot is someone's mod. Engine.ini now sets
  `r.AntiAliasingMethod=4` (TSR); not yet checked in game. The game's own default method is unconfirmed (one guide says TAA);
  `DefaultEngine.ini` is inside the Oodle-compressed `FFRS-Windows.pak`.
- **AA Method menu row (in progress, 2026-10-25):** the game ships with `r.AntiAliasingMethod=1` (FXAA; read live). The exe
  has a handler tag `Delegate.UI.System.Option.Root.GraphicSetting.AAType` that no menu row uses (rows NewRow_5/_7 were removed).
  Menu rows set the cvar named in their `Command` text. `tools\ffrs_build_aa_menu.py` clones the AA row into "AA Method"
  (Command `r.AntiAliasingMethod`, AAType tag, new choice table `DT_OP_GraphicSetting_AAMethod`). Edited with UAssetGUI v1.1.0
  (`tools\ffrs\UAssetGUI`, mappings `work\ffrs\FFRS.usmap`, copied to `%LOCALAPPDATA%\UAssetGUI\Mappings\FFRS.usmap`).
  First test build crashed the game at startup ("Bad name index 56/44"): new names must go below
  `NamesReferencedFromExportDataCount`, because the Zen conversion keeps only that many. Builder fixed.
  **Done (2026-10-26):** verified with the FFRSCvarWatch UE4SS logger that the AAType handler passes the choice index
  straight to `r.AntiAliasingMethod` (index 2 → 2, index 4 → 4), after Apply plus the "settings will be saved" Yes.
  The choice persists: after a restart the game starts with the saved value (4). Final row "Off/FXAA/TAA/MSAA/TSR"
  (MSAA kept because the indices are the engine values). Installed as `Paks\~mods\zz_FFRS_AAMethod_P`; shareable
  `dist\FFRS-AAMethodMenu.zip`. UE4SS removed again. Engine.ini keeps `r.AntiAliasingMethod` commented out,
  because an ini value overrides the menu. Menu keys when driving the game: W/S/A/D move, Enter confirms, R Apply,
  C Back, Q/E switch tabs (arrow keys don't work).
- **Steam Cloud** (`userdata\71265947\3259780\remotecache.vdf`) syncs only `FFRS/Steam/<id>/GameSaveData0–3.sav`.
  Options (`OptionSaveData.sav`), Engine.ini, GameUserSettings.ini and mods stay local.

### FFRS text and localisation (2026-10-26)
- Source text is Japanese, in 870 StringTables (`/Game/Datatable/Strings/...`, no per-language copies): 30,165 entries,
  24,299 in Japanese, ~521k Japanese characters (762 event tables, quest/story summaries, items, skills, UI).
  `tools\ffrs_stringtable.py` reads them.
- Translations: `FFRS/Content/Localization/Game/<lang>/Game.locres` in the legacy `FFRS-Windows.pak` (not in the patch pak):
  de, en, es, fr, is, ja, ko, zh-Hans, zh-Hant. locres v3, 955 namespaces (= string-table names, e.g. `ST_SkillName`),
  26,725 entries. `tools\ffrs_pak.py` reads pak v11 (Oodle via retoc's `oo2core_9_win64.dll`, export `OodleLZ_Decompress`);
  `tools\ffrs_locres.py` reads and writes locres. Extracted copies: `work\ffrs\loc\locres\base`.
- The official English is incomplete: 2,098 en entries (160k chars) are still Japanese, including 672 main-chapter event
  lines, 378 skill descriptions, 221 sub-event lines and 179 main summaries.
- Relocalisation route: build a new `en/Game.locres` from the Japanese source (reuse namespace, key and source hashes),
  pack it into a small legacy .pak in `~mods` (`tools\ffrs_pakwrite.py`, v11, format checked against the base pak).
- **Pilot pak built (2026-10-26):** `work\ffrs\loc\zz_FFRS_Retranslation_P.pak` (3,049,480 bytes), 2,730 entries retranslated
  (1,450 pilot entries plus 1,280 Chapter 3 entries); every other entry is the official English. Workflow: `tools\ffrs_tl.py`
  (view/add/check/build), batches in `work\ffrs\loc\batches`, glossary `work\ffrs\loc\glossary.md`,
  `tools\ffrs_append_chapter.py <nn>` adds a chapter. `tools\ffrs_verify_pak.py` passed (all translated entries correct,
  the other 23,995 match the official English, no hash mismatches). **In game the locres pak was never read** (official
  text still showed), so that route is dropped.
- **StringTable route (2026-10-26):** `tools\ffrs_build_st_mod.py` writes the English into the StringTable source strings
  (UAssetGUI tojson/fromjson, `Value` = list of [key, source]) and packs `work\ffrs\loc\st_mod\zz_FFRS_Retranslation_P`
  (.utoc 13,677 / .ucas 393,035 / .pak 347 bytes) with retoc to-zen. A changed source string makes the locres translation stale
  (SourceStringHash mismatch), so the table text shows. Table namespace = first "ST_" string in the .uexp (not always
  the file name). 130 tables / 2,602 entries patched; 4 namespaces (128 entries) exist only in the locres, with no
  StringTable asset in any container, and are skipped. Verified with `work\ffrs\loc\st_verify_exact.py` (mod converted back
  with the base global container: all 130 tables identical to the patched JSON, 0 untranslated entries changed).
  **Installed and tested: the official English still showed.** This game keeps the locres translation even when the
  source string changes, so the stale-hash idea doesn't work here.
- **Namespace-rename route (current):** `ffrs_build_st_mod.py` now also renames each patched table's TableNamespace
  (original + `_FFRSRT`). The en Game.locres is keyed by (namespace, key), so the renamed tables get no locres match and the
  game must show their own source strings. Dialogue refers to tables by asset path + key, so lookups still resolve.
  Untranslated keys in those tables get the official English (by original namespace + key) so they don't fall back to
  Japanese. Build: 130 tables, 2,602 translated entries, 2,882 untranslated entries filled with official English,
  0 left Japanese, 48 kept as-is (no official entry, not Japanese). Mod: `work\ffrs\loc\st_mod\zz_FFRS_Retranslation_P`
  (.utoc 13,677 / .ucas 412,860 / .pak 347 bytes). Verified with `work\ffrs\loc\st_verify_exact.py` (all 130 tables
  round-trip identical and carry the suffixed namespace; every translated, filled and kept entry correct).
  Not installed or tested in game yet. Re-run for a new chapter: `ffrs_append_chapter.py`, translate, then `ffrs_build_st_mod.py`.
- Steal (see the Steal section): every stealable enemy has StealItemRate 5 and the global rare rate is 25. Thief's
  Know-how (+50) comes from the accessory 盗賊の小手 (item 12028, 4,000 gil, airship accessory shop from Chapter 5).
  Zidane's Awakening: level 1 Thief's Proof, level 2 Keen Eye (+50 rare), level 4 Rare Hunter. The exact formula is unconfirmed.

- **Retranslation CONFIRMED working in game (2026-10-26)** via the namespace-renamed StringTable mod
  (`tools\ffrs_build_st_mod.py`, installed as `Paks\~mods\zz_FFRS_Retranslation_P.*`). The user's test was a town-chatter
  NPC line. Lesson: town chatter (`ST_FEV_*` FreeTalk tables) is separate from story/side-event tables, so before naming
  a test line, look up which namespace the on-screen text comes from (search the en locres for the exact text).
  Coverage: Chapters 2-3 story and side events, skill/system gap entries, plus two FEV lines used for the test.
  Not covered: town chatter for any chapter; Chapters 1 and 4-8.
- **Full retranslation built (2026-10-26), not installed.** Every Japanese entry of the ja Game.locres is translated:
  26,012 entries in `work\ffrs\loc\translations.json` (pilot + Chapter 3) plus `translations_<part>.json` for parts
  chat1, chat2, main1-main5 (source lists `work_<part>.json`, made by `tools\ffrs_make_parts.py`; backups of the part
  files in `work\ffrs\loc\parts_backup`). `ffrs_make_parts.py 1 1` finds 0 untranslated entries.
  Integration checks (helper scripts in the session scratchpad, not kept): markup tokens (`<...>` tags, `{...}`
  placeholders, printf-style `%` codes) and line-break counts identical to the Japanese in all entries, 0 mismatches;
  `ffrs_tl.py check` 0 problems in every part; identical Japanese lines unified across parts on the most common English
  (267 groups, 356 entries; 96 groups of short dialogue replies left as they were); 22 term renderings that differed
  between parts unified (75 entries; the decisions are at the end of `glossary.md`); the manhole code side event
  made consistent (six hidden parts, same visible part in each clue, answer matches). The part glossaries were appended
  to `glossary.md` (136 lines, 12 exact duplicates skipped); the `glossary_<part>.md` files are kept.
  Build (`tools\ffrs_build_st_mod.py`): 856 tables, 24,359 translated entries, 681 untranslated keys filled with
  official English, 0 left Japanese, 4,126 kept as-is (not Japanese, no official entry). Not applied: 362 translated
  keys that exist only in the locres, not in their StringTable, and 97 locres-only namespaces (1,291 entries) with no
  StringTable asset. Mod: `work\ffrs\loc\st_mod\zz_FFRS_Retranslation_P` (.utoc 87,532 / .ucas 2,334,444 / .pak 347 bytes).
  Verified with `work\ffrs\loc\st_verify_full.py` (checks every table the build patched; converts the mod back with
  retoc): 856/856 tables present, round-trip identical, suffixed namespace; 24,359 translated, 681 filled and 4,126 kept
  entries all correct, 0 wrong.
- **Review pass integrated (2026-10-31), rebuilt, not installed.** After the per-part review (batches
  `work\ffrs\loc\batches\review_*.tsv`), a post-review integration changed 313 entries across all parts (backups before it:
  `work\ffrs\loc\parts_backup_review`). Work done: identical Japanese unified across parts (24 longer lines plus 30 copies
  in repeated summon/finale/side-event scenes; 78 short context-dependent replies left as they were); voice-guide rules
  applied to every copy (no contractions for summons and formal/archaic speakers; one added-slang word removed; stammer
  capitalisation normalised in 53 entries); open term questions decided (gate capitalisation, an old equipment name, a
  skill-name spelling, the Mom/Dad family term, a UI playback label) and recorded under "Review-pass integration
  decisions" at the end of `glossary.md`; sweeps for wrong pronouns of recurring characters and for stray lines in the
  cumulative recap chains found nothing to fix (1,724 recap prefix pairs consistent); 1 full-width space removed; 0
  line-break/placeholder/markup problems (`ffrs_tl.py check` 0 problems in every part). Text fit: 147 short-field
  entries (names, skills, map names, objectives, options) were >40% and >12 characters longer than an official string of
  <=24 characters; shortened, leaving 39 that are still long but reasonable (chapter titles kept as in the glossary).
  The code-puzzle mark ● (unused by every official Latin-script language) became * in 6 entries. Build
  (`tools\ffrs_build_st_mod.py`): 856 tables, 24,359 translated, 681 filled, 4,126 kept, 0 left Japanese; mod
  `work\ffrs\loc\st_mod\zz_FFRS_Retranslation_P` (.utoc 87,532 / .ucas 2,333,579 / .pak 347 bytes). `st_verify_full.py`:
  856/856 tables round-trip identical with the suffixed namespace; all translated/filled/kept entries correct, 0 wrong.

- **Optional variant: official ability names (2026-11-01), not installed.** `tools\ffrs_official_names_overlay.py` writes
  `work\ffrs\loc\variant_official_names\overlay.json` (979 entries: 897 name-table keys set to the official English in
  ST_SkillName/ST_CommandSkillName/ST_PassiveSkillName/ST_MasterSkillName, 168 keys whose official en is still Japanese keep
  ours, 27 item-use skill keys keep our item name to match the inventory; 82 other lines get the official
  ability name where the official line uses it). `ffrs_build_st_mod.py --variant
  official-names` applies it (intermediates in `variant_official_names\`, mod in `work\ffrs\loc\st_mod_official_names`, same
  file names as the main mod). Verified with `work\ffrs\loc\st_verify_official_names.py` (0 wrong, 0 Japanese).
  Package `dist\FFRS-FaithfulRetranslation-OfficialAbilityNames-v1.0.zip`. The default build is unchanged; note that
  `retoc to-zen` output is not byte-deterministic between runs (same input gives different .ucas/.utoc hashes, but
  identical assets after `to-legacy`).

- **Detailed-description compat add-on (2026-11-02), not tested in game.** Nexus FFRS mod 3 ("Detailed Item and Skill
  Description") is a legacy `.pak` holding only an en `Game.locres` (955 namespaces, same keys and source hashes as the
  official one) plus a `.utoc`/`.ucas` that are byte-identical copies of the game's `global.utoc`/`global.ucas` (a dummy
  IoStore pair, most likely what makes the legacy pak mount; our pilot locres pak had none, which may be why it was never
  read). Its text differs from the official en in 3 namespaces only: ST_SkillDescription 553, ST_PassiveSkillDescription
  297, ST_ConsumablesDescription 45 (895 entries, no added/removed keys; it fixes none of the official still-Japanese
  entries). `tools\ffrs_build_desc_compat.py` packs the stock legacy tables (original namespace) for those 3 into
  `work\ffrs\loc\st_mod_desc_compat\zzz_FFRS_Retranslation_DescCompat_9_P` (.utoc 740 / .ucas 118,882 / .pak 347) and
  verifies the round trip (6/6 files byte-identical to `legacy\`). The `_9_P` suffix gives read order +1000 vs +100 for
  `zz_..._P` (UE chunk-version rule), avoiding a same-order tie. Trade-off: with it, 446 description entries (378 skill,
  68 passive) show whatever the locres has, i.e. Japanese. Package `dist\FFRS-FaithfulRetranslation-DetailedDescCompat-v1.1.zip` (renamed to -v1.2.zip on 2026-11-02, contents unchanged).

- **v1.2 (2026-11-02), not installed.** Two crossover names restored to the Japanese in the main translation (user-approved):
  the character Tina (official English Terra; 24 lines) and the spell Melton (official Meltdown, ours was Merton/Meltdown;
  3 lines). Only lines whose Japanese has the name were edited (Terra Rat and the planet Terra are different names and
  stay). Backups: `work\ffrs\loc\parts_backup_names12`; `glossary.md` updated. The official-names variant shows the
  official spell name, but keeps Tina inside official ability names (`RESTORED_CHAR_NAMES` in
  `tools\ffrs_official_names_overlay.py`; overlay now 980 entries). README play-test line: Chapter 4 and partway into
  Chapter 5. Packages: `dist\FFRS-FaithfulRetranslation-v1.2.zip`, `...-OfficialAbilityNames-v1.2.zip`,
  `...-DetailedDescCompat-v1.2.zip`.

- **v1.2b main-file names (2026-11-02, user-approved), not installed.** Japanese-faithful forms in the main translation,
  only where the Japanese line has the term: Kururu (was Krile, 1 line) and 10 series terms (Minimum, Morbol,
  Sabotender, Pudding, Last Elixir, Gil Turtle, Phoenix Tail, Echo Grass, Panacea, Excalipur; 66 lines incl. name-table
  keys and their article/plural keys). Enemy names whose Japanese is a different word keep the old English (e.g. the
  Jumbo/Mini/Metal Cactuar family; renamed in v1.2c, below). Backups: `work\ffrs\loc\parts_backup_names12b` (6 translation files + glossary);
  `glossary.md` has a "v1.2b crossover-name decisions" section. `ffrs_tl.py check` 0 problems in all parts; rebuilt
  (856 tables, 24,359 translated, 681 filled, 4,126 kept); `st_verify_full.py` 0 wrong; repackaged
  `dist\FFRS-FaithfulRetranslation-v1.2.zip`.
- **v1.2c (2026-11-02, user-approved):** the Cactuar-family enemies get romanized Japanese names in the style of
  Sabotender (Jabotender, Colossal Jabotender, Minitender, Metal Saboten, Metal Miniten, Metal Jaboten; 7 lines,
  all in translations_main3.json). Backups: `work\ffrs\loc\parts_backup_names12c`; glossary section "v1.2c".
  Main rebuilt, verified and repackaged; Story Only regenerated (the names only occur in stock tables there).
- **Story Only variant (2026-11-02), not installed; replaces the official-names variant.** Only story/dialogue tables
  are patched (`story_category()` in `tools\ffrs_story_only_overlay.py`; 755 tables with StringTable assets, 15,043 entries,
  incl. quest-board titles, whose official English is all Japanese); every other table is stock and not in the container. In story lines every name
  or term whose Japanese is in the line uses the official English (name-table terms + a curated glossary list in the
  script; auto-swap plus `HAND_FIXES`), checked per line (0 mismatches; the check covers terms whose official form
  differs from ours). Overlay `work\ffrs\loc\variant_story_only\overlay.json` + `story_tables.json`; build
  `ffrs_build_st_mod.py --variant story-only` (new `--tables` option) -> `work\ffrs\loc\st_mod_story_only`; verify
  `work\ffrs\loc\st_verify_story_only.py`. Trade-off: stock tables keep the official English's still-Japanese
  entries (737, mainly skill names/descriptions). Package `dist\FFRS-FaithfulRetranslation-StoryOnly-v1.2.zip`; the
  Detailed Description mod works with it without the add-on (add-on README now says main file only).
  Superseded: `variant_official_names\`, `st_mod_official_names\`, `tools\ffrs_official_names_overlay.py` (left in
  place; its overlay was regenerated once with item names before the scope change and its verifier was not updated)
  and the OfficialAbilityNames package (deleted).

- **v1.3 text-box overflow fix (2026-11-07), not installed.** The dialogue box holds 3 visual lines; the game also
  word-wraps long lines (~68-70 characters in the log screen). `tools\ffrs_check_overflow.py [WIDTH] [--variant
  story-only] [--list FILE]` counts entries per table group (no text) that need more than 3 lines when every manual
  line is word-wrapped at WIDTH (default 62; tags count 0, {placeholders} 10). Story tables with 4+ manual lines (as in
  the Japanese: bulletin articles, long notices) count as scrolling panels. Panels are only "flagged" when ours needs
  more lines than the official AND is >25% longer; "at risk" = flagged and wrapping beyond both the Japanese line
  count and every official entry of that table. Main: dialogue over budget 122 -> 1 (the user-reported line, kept as
  approved: 63 characters with its opening quote); panels at risk 34 -> 2 (bulletin articles, a wide panel; left).
  156 dialogue/panel entries changed in 7 translation files (backups `work\ffrs\loc\parts_backup_overflow`), incl. the 27
  MasterSkillDescription13xxxxx entries and 2 clue-quote lines kept consistent with a shortened clue list.
  Story Only: 0 dialogue over after one new `HAND_FIXES` entry (an official name made one line longer).
  Short labels (same release): Active Time Chat titles must be <= 25 characters (the list cut a 28-character title);
  every other label/title table is held to its longest official English entry (objectives may wrap, so only longer
  than the official maximum counts). 59 more entries shortened (ATC titles, chapter titles + their trophy lines,
  nameplates, side-event quest titles, objectives, menu labels/footers, 6 item/enemy names + mentions; decisions in
  the "v1.3 label-length decisions" section of `glossary.md`). Left: ST_UI_Option_GamePad (official still Japanese,
  no baseline), ST_QuestBoardTitle (no official English), 1 MASTER skill name and 5 shop unlock lines (1 over).
  Story Only: one more `HAND_FIXES` entry (an objective). 215 entries changed in total.
  `ffrs_tl.py check` 0 problems; main and Story Only rebuilt and verified (0 wrong, 0 term mismatches). READMEs:
  played through Chapter 5 and partway into Chapter 6. Packages are v1.3:
  `dist\FFRS-FaithfulRetranslation-v1.3.zip`, `dist\FFRS-FaithfulRetranslation-StoryOnly-v1.3.zip`.

### FFRS 2x Mastery Points (2026-10-23)
- MR = Vision Mastery Rank. The battle MRP multiplier is `MRPointRate` in `/Game/Datatable/Difficulty/DT_GameDifficultyParam`
  (row struct `GAME_DIFFICULTY_PARAM`, `/Script/mucha`; read by `GetCurDifficultyMRPointRate`). Field order (from the exe's name
  strings at 0x0881A008): difficulty enum, EnemyHpRate, EnemyBreakRate, EnemyAgilityRate, DamageTakenRate, DamageGivenRate, ExpRate,
  MoneyRate, MRPointRate. Original: Easy 0.6/0.4/0.8/0.6/1.1/1/1/1, Normal all 1, Expert 1.6/1.6/1.4/1.4/0.8/1/1/1.5.
- `tools\ffrs_patch_mrp.py` doubles MRPointRate (Easy/Normal 2.0, Expert 3.0) and checks the layout. Mod: `Paks\~mods\zz_FFRS_2xMRP_P`
  (1.4 KB); shareable `dist\FFRS-2xMRP.zip`. The game boots with it; the user reports the in-game MRP gain looks doubled (2026-10-23).
- The same table holds EXP and gil rates (ExpRate, MoneyRate) if 2x EXP/gil is ever wanted.

