# FINAL FANTASY RESONANCE: Faithful English Retranslation

The game's script, retranslated directly from the original Japanese. It aims to keep the original meaning, tone and character personalities, without the added slang, accents and rewritten lines of the official localization. Japanese voices are recommended, since the text matches what the characters say.

This repository holds the translation and the tools that build it. **It contains no game files.** To play, download a release (see [Install](#install)).

> **Spoiler warning:** the glossaries, voice guide and translation files in `work/ffrs/loc/` cover the whole game, including late-game story.

## Comparison

Chapter 2 opening (no spoilers):

| Official | This mod |
|---|---|
| Aye, my pleasure—took extra care at the helm. Can't have anything happen to knights of Grandshelt now, can we? | I had a knight of Grandshelt aboard, so it would've been trouble if anything happened. I put my all into steering. |
| ...It's a whole city made of steel—sticks out like a silvery sore thumb. Ya can't miss it. | ...It's a city made of steel, so you'll know it right away. |

## Two versions (install only one)

| Version | What's retranslated |
|---|---|
| **Main** (recommended) | Everything: the story, plus names, items, menus and descriptions |
| **Story Only** | The story only: dialogue, NPC chatter and quest text. Names, items, menus and descriptions stay official English |

- Both versions use the same file names, so the one installed last replaces the other. Switching is safe mid-playthrough.
- **Using "Detailed Item and Skill Description"?** Use Story Only, which works with that mod as-is.
- **Names in the Main version** follow the Japanese. That covers classic series terms (Tina, Kururu, Melton, Phoenix Tail, Sabotender) and this game's own terms ("Temples" instead of "Shrines"). Returning characters whose English names are already spellings of their Japanese names (Firion, Bartz) keep them.
- **Battle voice lines** are audio only, so they aren't translated.

## Install

Requires FINAL FANTASY RESONANCE **version 1.0.1.0** (Steam, PC) with the text language set to English.

1. Open the game's folder: in Steam, right-click the game > **Manage > Browse local files**.
2. Copy the `FFRS` folder from the release archive into it and merge.
3. Check that you now have three `zz_FFRS_Retranslation_P` files in:
   ```
   FINAL FANTASY RESONANCE\FFRS\Content\Paks\~mods\
   ```

- **Vortex:** works as well.
- **Steam Deck / Linux:** same files, same folder. It's untested, but the mod is data files only.
- **Uninstall:** delete the three files.

This mod changes text only. It has no gameplay changes, no programs or scripts, and doesn't affect saves. It conflicts with other mods that change the game's text.

**AI-assisted translation.** Translated with Claude (Anthropic) from the Japanese, then reviewed against the Japanese and checked for consistency. It's not a professional translation, so occasional mistakes are possible. It was play-tested through the whole main story. Post-game content was checked as text only.

## Repository layout

| Path | Contents |
|---|---|
| `work/ffrs/loc/translations*.json` | The translation, keyed by the game's text IDs |
| `work/ffrs/loc/variant_*/` | Overlays for the Story Only and older Official Names variants |
| `work/ffrs/loc/*.md` | Glossaries, voice guide and the briefs used for translating and reviewing |
| `work/ffrs/loc/st_*.py` | Verifiers for the built mods |
| `tools/ffrs_*.py` | Readers and writers for UE5 .pak, .locres and StringTable assets, build, overflow check and pak verification |
| `tools/usmap_*.py`, `tools/uasset_*.py`, `tools/dt_tojson.py` | Unreal Engine schema and asset helpers |
| `src/` | Small UE4SS Lua helper mods used during development |
| `install/`, `tools/*.ps1` | Install, uninstall and helper scripts |
| `dist/Nexus/` | The mod page text |
| `NOTES.md` | Working notes on the game's formats and the pipeline |

## Building

The tools read your own installed copy of the game and never ship any of it. Extracted files and build output are git-ignored. You also need these third-party tools, which aren't included:
- [retoc](https://github.com/trumank/retoc)
- [UAssetGUI / UAssetAPI](https://github.com/atenfyr/UAssetGUI)
- [UE4SS](https://github.com/UE4SS-RE/RE-UE4SS)

Steps:
1. Run `tools/ffrs_build_st_mod.py` to build the IoStore mod from the translations.
2. Run `tools/ffrs_story_only_overlay.py` to build the Story Only overlay.
3. Run `tools/ffrs_check_overflow.py` to check dialogue box overflow.
4. Run the `work/ffrs/loc/st_verify_*.py` scripts to verify each built variant.

See `NOTES.md` for details.

## License and credits

- The translation and tools are © 2026 convoyflare, all rights reserved. You may read the source and use it to play, but not reupload, redistribute or sell it. See [LICENSE](LICENSE).
- FINAL FANTASY RESONANCE © SQUARE ENIX CO., LTD. All rights reserved. FINAL FANTASY and SQUARE ENIX are trademarks or registered trademarks of Square Enix Holdings Co., Ltd. The original Japanese script and all game content belong to Square Enix.
- Unreal Engine is a trademark of Epic Games, Inc.
- Translation produced with Claude (Anthropic).

This is an unofficial, non-commercial fan mod, not affiliated with, endorsed by or sponsored by Square Enix, Epic Games or Anthropic. It is free and must never be sold or put behind a paywall. You need your own copy of the game. If the rights holder requests removal, it will be taken down.
