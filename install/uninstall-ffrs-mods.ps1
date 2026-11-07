# Removes the FFRS nearest-sprite mod pak and/or UE4SS from FINAL FANTASY RESONANCE.
param([switch]$KeepPak, [switch]$KeepUE4SS)
$game = "F:\SteamLibrary\steamapps\common\FINAL FANTASY RESONANCE\FFRS"
if (-not $KeepPak) {
    Remove-Item "$game\Content\Paks\~mods\zz_FFRSNearestSprites_P.*" -ErrorAction SilentlyContinue
}
if (-not $KeepUE4SS) {
    Remove-Item "$game\Binaries\Win64\dwmapi.dll" -ErrorAction SilentlyContinue
    Remove-Item "$game\Binaries\Win64\ue4ss" -Recurse -Force -ErrorAction SilentlyContinue
}
# Config tweaks: delete %LOCALAPPDATA%\FFRS\Saved\Config\Windows\Engine.ini and restore
# GameUserSettings.ini.bak-2026-10-23 to undo those too.
