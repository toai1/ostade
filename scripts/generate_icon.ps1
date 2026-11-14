param(
    [string]$OutputPath = (Join-Path (Split-Path -Parent $PSScriptRoot) "installer\icon.ico"),
    [string]$ElectronOutputPath = (Join-Path (Split-Path -Parent $PSScriptRoot) "electron\icon.ico")
)

Add-Type -AssemblyName System.Drawing

$sizes = @(256, 64, 48, 32, 16)
$bitmaps = @()

foreach ($size in $sizes) {
    $bmp = New-Object System.Drawing.Bitmap($size, $size)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = "HighQuality"

    # Background gradient
    $brush = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
        (New-Object System.Drawing.Point(0, 0)),
        (New-Object System.Drawing.Point($size, $size)),
        [System.Drawing.Color]::FromArgb(0x22, 0x44, 0xCC),
        [System.Drawing.Color]::FromArgb(0x66, 0x22, 0x88)
    )
    $g.FillRectangle($brush, 2, 2, $size-4, $size-4)

    # Draw "CX" letters
    $fontSize = [Math]::Max(12, $size * 0.45)
    $font = New-Object System.Drawing.Font("Arial", $fontSize, [System.Drawing.FontStyle]::Bold)
    $brush2 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
    $g.DrawString("CX", $font, $brush2, $size * 0.08, $size * 0.15)

    $font.Dispose()
    $brush.Dispose()
    $brush2.Dispose()
    $g.Dispose()

    $bitmaps += $bmp
}

# Build multi-resolution ICO file
$icoStream = New-Object System.IO.MemoryStream
$writer = New-Object System.IO.BinaryWriter($icoStream)
$writer.Write([uint16]0)       # reserved
$writer.Write([uint16]1)       # ICO type
$writer.Write([uint16]$bitmaps.Count)  # image count

$offset = 6 + $bitmaps.Count * 16
$imageData = New-Object System.Collections.ArrayList

foreach ($bmp in $bitmaps) {
    $ms = New-Object System.IO.MemoryStream
    $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
    $pngData = $ms.ToArray()
    $ms.Close()
    $imageData.Add($pngData) | Out-Null
}

for ($i = 0; $i -lt $bitmaps.Count; $i++) {
    $bmp = $bitmaps[$i]
    $w = if ($bmp.Width -eq 256) { 0 } else { $bmp.Width }
    $h = if ($bmp.Height -eq 256) { 0 } else { $bmp.Height }
    $writer.Write([byte]$w)
    $writer.Write([byte]$h)
    $writer.Write([byte]0)  # colors
    $writer.Write([byte]0)  # reserved
    $writer.Write([uint16]1)  # planes
    $writer.Write([uint16]32)  # bpp
    $writer.Write([uint32]$imageData[$i].Length)  # size
    $writer.Write([uint32]$offset)  # offset
    $offset += $imageData[$i].Length
}

foreach ($data in $imageData) {
    $writer.Write($data)
}

$writer.Close()

$icoBytes = $icoStream.ToArray()
$icoStream.Close()

foreach ($bmp in $bitmaps) { $bmp.Dispose() }

foreach ($path in @($OutputPath, $ElectronOutputPath)) {
    $dir = Split-Path -Parent $path
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    [System.IO.File]::WriteAllBytes($path, $icoBytes)
    Write-Host "Icon created: $path (multi-res)"
}
