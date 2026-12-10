# FINAL FANTASY RESONANCE: Faithful English Retranslation

The game's script, retranslated directly from the original Japanese.

| | |
|---|---|
| **Game** | FINAL FANTASY RESONANCE (Steam, version 1.0.1.0) |
| **Mod version** | 1.5 |
| **Status** | Finished: no new features planned |
| **Author** | convoyflare |
| **Download** | [Nexus Mods page](https://www.nexusmods.com/finalfantasyresonance/mods/255) |

> **Unofficial fan project.** This repository contains no original game files or executables. You need your own legitimate copy of the game.

> **Spoiler warning:** the glossaries, voice guide and translation files in `work/ffrs/loc/` cover the whole game, including late-game story.

## Overview

This mod replaces the game's English text with a new translation of the Japanese script. It aims to keep the original meaning, tone and character personalities, without the added slang, accents and rewritten lines of the official localization. Japanese voices are recommended, since the text matches what the characters say.

Chapter 2 opening (no spoilers):

| Official | This mod |
|---|---|
| Aye, my pleasure—took extra care at the helm. Can't have anything happen to knights of Grandshelt now, can we? | I had a knight of Grandshelt aboard, so it would've been trouble if anything happened. I put my all into steering. |
| ...It's a whole city made of steel—sticks out like a silvery sore thumb. Ya can't miss it. | ...It's a city made of steel, so you'll know it right away. |

## Versions and features

| Version | What's retranslated |
|---|---|
| **Main** (default) | Everything: the story, plus names, items, menus and descriptions |
| **Story Only** | The story only: dialogue, NPC chatter and quest text. Names, items, menus and descriptions stay official English |

- Install only one. Both use the same file names, so the one installed last replaces the other. Switching is safe mid-playthrough.
- **Using "Detailed Item and Skill Description"?** Use Story Only, which works with that mod as-is.
- **Names in the Main version** follow the Japanese. That covers classic series terms (Tina, Kururu, Melton, Phoenix Tail, Sabotender) and this game's own terms ("Temples" instead of "Shrines"). Returning characters whose English names are already spellings of their Japanese names (Firion, Bartz) keep them.

## Requirements

- FINAL FANTASY RESONANCE version 1.0.1.0 on Steam (PC), with the text language set to English.

## Installation

1. Open the game's folder: in Steam, right-click the game > **Manage > Browse local files**.
2. Copy the `FFRS` folder from the release archive into it and merge.
3. Check that you now have three `zz_FFRS_Retranslation_P` files in:
   ```
   FINAL FANTASY RESONANCE\FFRS\Content\Paks\~mods\
   ```

**Vortex:** click "Mod Manager Download" on the Nexus Mods page and enable the mod.

**Steam Deck / Linux:** the same files in the same folder. The mod is data files only, so it should work the same under Proton. Not tested.

## Uninstallation

Disable the mod in Vortex, or delete the three `zz_FFRS_Retranslation_P` files from `FFRS\Content\Paks\~mods\`.

## Compatibility and known limitations

- **Tested on:** Windows, Steam version 1.0.1.0, played through the whole main story. Post-game content was checked as text only. Anything not listed is untested.
- **Conflicts with:** other mods that change the game's text.
- **Game updates:** if a game update causes problems, remove the mod.
- Text only: no gameplay changes, no programs or scripts, and saves aren't affected.
- Battle voice lines are audio only (the game has no text for them), so they aren't translated.

## Support

This mod is provided as is. It is finished, and no new features are planned. Updates for future game patches are not guaranteed.

Report clearly wrong lines or text that runs past its box on the [Nexus Mods page](https://www.nexusmods.com/finalfantasyresonance/mods/255), with a screenshot (please use spoiler tags). Fixes aren't guaranteed. GitHub issues are not monitored.

## How this was made

**AI-assisted.** The translation was produced with Claude (Anthropic) from the Japanese script, then reviewed against the Japanese and checked for consistency. It was directed, reviewed and tested by convoyflare. It is not a professional translation, so occasional mistakes are possible.

## Building from source

The tools read your own installed copy of the game and never ship any of it. Extracted files and build output are git-ignored. You need Python 3 and these third-party tools, which aren't included:
- [retoc](https://github.com/trumank/retoc)
- [UAssetGUI / UAssetAPI](https://github.com/atenfyr/UAssetGUI)
- [UE4SS](https://github.com/UE4SS-RE/RE-UE4SS)

Steps:
1. Run `tools/ffrs_build_st_mod.py` to build the IoStore mod from the translations.
2. Run `tools/ffrs_story_only_overlay.py` to build the Story Only overlay.
3. Run `tools/ffrs_check_overflow.py` to check dialogue box overflow.
4. Run the `work/ffrs/loc/st_verify_*.py` scripts to verify each built variant.

See `NOTES.md` for details.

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

## License

© 2026 convoyflare. The translation and tools are released under the [MIT License](LICENSE): you may use, change and share them, **as long as the copyright notice and credit to convoyflare are kept**.

The license covers only convoyflare's own work in this repository (the translation text and the tools). FINAL FANTASY RESONANCE, its Japanese script and all other game content belong to SQUARE ENIX CO., LTD. and its licensors and are not covered by this license. Third-party tools stay under their owners' terms.

## Credits

- [retoc](https://github.com/trumank/retoc) (trumank), [UAssetGUI / UAssetAPI](https://github.com/atenfyr/UAssetGUI) (atenfyr) and [UE4SS](https://github.com/UE4SS-RE/RE-UE4SS) (UE4SS-RE team), used for modding, not included
- Translation produced with Claude (Anthropic)

## Legal notice

FINAL FANTASY RESONANCE © SQUARE ENIX CO., LTD. All rights reserved. FINAL FANTASY and SQUARE ENIX are trademarks or registered trademarks of Square Enix Holdings Co., Ltd. The original Japanese script and all game content belong to Square Enix. Unreal Engine is a trademark of Epic Games, Inc. This is an unofficial, non-commercial fan project. It is not affiliated with, endorsed by or sponsored by Square Enix, Epic Games or Anthropic.

- It contains no original game files or executables, only the modified text needed for the translation.
- This mod is free. convoyflare does not sell it or accept payment for it.
- It is provided as is, without warranty of any kind, and convoyflare is not liable for any claim or damage arising from its use. Use it at your own risk.
- If a rights holder asks for its removal, it will be taken down. Rights holders can make contact through the [Nexus Mods page](https://www.nexusmods.com/finalfantasyresonance/mods/255).

**Official sources:** this GitHub repository and the [Nexus Mods page](https://www.nexusmods.com/finalfantasyresonance/mods/255) are the only official sources. Copies published anywhere else are not by convoyflare.
