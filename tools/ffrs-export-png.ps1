# Exports FFRS sprite color textures (uncompressed PF_B8G8R8A8, one mip) from legacy .uexp files to PNG.
# Only textures listed in the patched folder are exported (the ones that were originally bilinear).
# Layout at the end of the export: pixels, SizeX, SizeY, SizeZ, 12 zero bytes, package tag.
param(
    [string]$Legacy  = "C:\Users\<user>\Documents\FF Pixel Remaster Fix\work\ffrs\legacy",
    [string]$Patched = "C:\Users\<user>\Documents\FF Pixel Remaster Fix\work\ffrs\patched",
    [string]$Out     = "C:\Users\<user>\Documents\FF Pixel Remaster Fix\work\ffrs\original_png"
)
Add-Type -AssemblyName System.Drawing
$ok = 0; $bad = @()
Get-ChildItem "$Patched\FFRS\Content" -Recurse -Filter *.uexp | ForEach-Object {
    $rel = $_.FullName.Substring("$Patched\FFRS\Content\".Length)
    $b = [IO.File]::ReadAllBytes("$Legacy\FFRS\Content\$rel")
    $head = [Text.Encoding]::ASCII.GetString($b, 0, [Math]::Min(400, $b.Length))
    $fmt = $head.IndexOf('PF_B8G8R8A8')
    if ($fmt -lt 16) { $bad += $rel; return }
    $w = [BitConverter]::ToInt32($b, $fmt - 16); $h = [BitConverter]::ToInt32($b, $fmt - 12)
    # Mip 0 is followed by its SizeX, SizeY, SizeZ=1; with a mip chain it is not the last block
    $end = -1
    for ($i = $fmt + 12 + $w * $h * 4; $i -lt $fmt + 12 + $w * $h * 4 + 64; $i++) {
        if ([BitConverter]::ToInt32($b, $i) -eq $w -and [BitConverter]::ToInt32($b, $i + 4) -eq $h -and [BitConverter]::ToInt32($b, $i + 8) -eq 1) { $end = $i; break }
    }
    if ($end -lt 0) { $bad += $rel; return }
    $start = $end - $w * $h * 4
    $bmp = New-Object Drawing.Bitmap $w, $h, ([Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $data = $bmp.LockBits((New-Object Drawing.Rectangle 0, 0, $w, $h), 'WriteOnly', $bmp.PixelFormat)
    [Runtime.InteropServices.Marshal]::Copy($b, $start, $data.Scan0, $w * $h * 4)
    $bmp.UnlockBits($data)
    $dst = Join-Path $Out (($rel -replace '\.uexp$', '.png').ToLower())
    New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
    $bmp.Save($dst, [Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    $ok++
}
"exported $ok PNGs, $($bad.Count) skipped"
$bad | ForEach-Object { "  skip $_" }
