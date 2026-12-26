Add-Type -AssemblyName System.Drawing

$outDir = "C:\BRT Project\assets\textures\doors"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$w = 512; $h = 512
$bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::FromArgb(242, 184, 0)) # #F2B800 safety yellow
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality

$blackBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(16, 17, 20)) # #101114

# Seamless 45-degree diagonal black stripes (period = 128 px -> 64 px black, 64 px yellow)
$period = 128
$stripeW = 64
for ($offset = -$h; $offset -le ($w + $h); $offset += $period) {
    $pts = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF($offset, 0)),
        (New-Object System.Drawing.PointF(($offset + $stripeW), 0)),
        (New-Object System.Drawing.PointF(($offset + $stripeW - $h), $h)),
        (New-Object System.Drawing.PointF(($offset - $h), $h))
    )
    $g.FillPolygon($blackBrush, $pts)
}

$blackBrush.Dispose()
$path = Join-Path $outDir "hazard_black_yellow.png"
$bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()
Write-Host "Saved $path"
