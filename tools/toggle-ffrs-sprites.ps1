# Switches the FFRS nearest-neighbor sprite mod on or off (for before/after comparisons).
# Usage: toggle-ffrs-sprites.ps1 [-On | -Off]   (no switch = flip the current state)
param([switch]$On, [switch]$Off)
$content  = "F:\SteamLibrary\steamapps\common\FINAL FANTASY RESONANCE\FFRS\Content"
$enabled  = "$content\Paks\~mods"
# Outside Paks, so the game never mounts it
$disabled = "$content\ModsDisabled"
$pattern  = "zz_FFRSNearestSprites_P.*"

if (Get-Process FFRS-Win64-Shipping -ErrorAction SilentlyContinue) {
    Write-Error "Close the game first; paks are only read at startup."
    exit 1
}

$isOn = [bool](Get-ChildItem $enabled -Filter $pattern -ErrorAction SilentlyContinue)
$want = if ($On) { $true } elseif ($Off) { $false } else { -not $isOn }

if ($want -and -not $isOn) {
    New-Item -ItemType Directory -Force $enabled | Out-Null
    Move-Item "$disabled\$pattern" $enabled
} elseif (-not $want -and $isOn) {
    New-Item -ItemType Directory -Force $disabled | Out-Null
    Move-Item "$enabled\$pattern" $disabled
}
$state = if (Get-ChildItem $enabled -Filter $pattern -ErrorAction SilentlyContinue) { "ON (nearest-neighbor)" } else { "OFF (original bilinear)" }
"Sprite mod is now $state"
