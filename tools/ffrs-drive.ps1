# Sends keys to FFRS and captures the screen (for testing mods without manual input).
# Usage: ffrs-drive.ps1 -Keys "Return","Down" -Shot out.png [-Delay 800]
# -ShotWhileHeld captures while the last key is still down (e.g. mid-walk), after -Hold ms.
param([string[]]$Keys = @(), [string]$Shot, [int]$Delay = 800, [int]$Hold = 120, [switch]$ShotWhileHeld)
Add-Type -AssemblyName System.Drawing
Add-Type -Name U -Namespace FFRS -MemberDefinition @'
[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
[DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
[DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint type);
[DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
'@
[FFRS.U]::SetProcessDPIAware() | Out-Null
$vk = @{ Return = 0x0D; Escape = 0x1B; Up = 0x26; Down = 0x28; Left = 0x25; Right = 0x27; Space = 0x20;
         F7 = 0x76; F8 = 0x77; F9 = 0x78; F10 = 0x79; Tab = 0x09; Backspace = 0x08 }

$p = Get-Process FFRS-Win64-Shipping -ErrorAction Stop
if ([FFRS.U]::GetForegroundWindow() -ne $p.MainWindowHandle) {
    # An Alt tap lets a background process take the foreground
    [FFRS.U]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero); [FFRS.U]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)
    [FFRS.U]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
    Start-Sleep -Milliseconds 500
}
# Never send keys to whatever else is in front (e.g. Steam Big Picture)
if ($Keys.Count -gt 0 -and [FFRS.U]::GetForegroundWindow() -ne $p.MainWindowHandle) {
    throw "Game window is not in the foreground; no keys sent."
}
function Capture([string]$path) {
    $w = [FFRS.U]::GetSystemMetrics(0); $h = [FFRS.U]::GetSystemMetrics(1)
    $bmp = New-Object Drawing.Bitmap $w, $h
    $g = [Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen(0, 0, 0, 0, (New-Object Drawing.Size $w, $h))
    $bmp.Save($path, [Drawing.Imaging.ImageFormat]::Png)
    $small = New-Object Drawing.Bitmap $bmp, ([int]($w / 3)), ([int]($h / 3))
    $small.Save(($path -replace '\.png$', '_small.png'), [Drawing.Imaging.ImageFormat]::Png)
    "captured ${w}x${h}"
}

$vk += @{ Ctrl = 0x11; Shift = 0x10; Alt = 0x12; Numpad6 = 0x66 }
$last = $Keys.Count - 1
for ($n = 0; $n -le $last; $n++) {
    $chord = $Keys[$n]
    # "Ctrl+H" presses the parts in order and releases them in reverse
    $codes = foreach ($k in $chord -split '\+') { if ($vk.ContainsKey($k)) { $vk[$k] } else { [byte][char]$k.ToUpper() } }
    foreach ($code in $codes) {
        $ext = if ($code -in 0x25..0x28) { 1 } else { 0 }
        [FFRS.U]::keybd_event($code, [byte][FFRS.U]::MapVirtualKey($code, 0), $ext, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 40
    }
    Start-Sleep -Milliseconds $Hold
    if ($ShotWhileHeld -and $Shot -and $n -eq $last) { Capture $Shot; $Shot = $null }
    [array]::Reverse($codes)
    foreach ($code in $codes) {
        $ext = if ($code -in 0x25..0x28) { 1 } else { 0 }
        [FFRS.U]::keybd_event($code, [byte][FFRS.U]::MapVirtualKey($code, 0), $ext -bor 2, [UIntPtr]::Zero)
    }
    Start-Sleep -Milliseconds $Delay
}
if ($Shot) { Capture $Shot }
