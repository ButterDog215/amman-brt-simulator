Add-Type -AssemblyName System.Drawing

$outDir = "C:\BRT Project\assets\textures\interior"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function U($s) { return [System.Text.RegularExpressions.Regex]::Unescape($s) }

function New-Canvas24([int]$w, [int]$h, [System.Drawing.Color]$bg) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.Clear($bg)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    return @($bmp, $g)
}

function Save-Png($bmp, $g, [string]$name) {
    $path = Join-Path $outDir $name
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Host "Saved $name"
}

# ==============================================================================
# 1. cabin_floor_speckled.png (512 x 512 seamless dark-charcoal anti-slip floor)
# ==============================================================================
$bmp, $g = New-Canvas24 512 512 ([System.Drawing.Color]::FromArgb(43, 46, 51)) # #2B2E33
$rng = New-Object System.Random(2026)
$speckCols = @(
    [System.Drawing.Color]::FromArgb(145, 152, 162),
    [System.Drawing.Color]::FromArgb(105, 118, 138),
    [System.Drawing.Color]::FromArgb(80, 110, 155),
    [System.Drawing.Color]::FromArgb(190, 194, 200),
    [System.Drawing.Color]::FromArgb(24, 26, 30)
)
$brushes = $speckCols | ForEach-Object { New-Object System.Drawing.SolidBrush($_) }
for ($i = 0; $i -lt 3200; $i++) {
    $x = $rng.Next(0, 512)
    $y = $rng.Next(0, 512)
    $sz = $rng.Next(2, 5)
    $b = $brushes[$rng.Next(0, $brushes.Length)]
    $g.FillRectangle($b, $x, $y, $sz, $sz)
}
foreach ($b in $brushes) { $b.Dispose() }
Save-Png $bmp $g "cabin_floor_speckled.png"

# ==============================================================================
# 2. ac_grille_tri.png (512 x 512 seamless white panel w/ dense dark triangular holes)
# ==============================================================================
$bmp, $g = New-Canvas24 512 512 ([System.Drawing.Color]::FromArgb(236, 238, 236))
$holeBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(34, 38, 42))
$stepX = 32; $stepY = 32
for ($row = 0; $row -lt 16; $row++) {
    $y0 = $row * $stepY
    for ($col = 0; $col -lt 16; $col++) {
        $x0 = $col * $stepX
        # Upward triangle
        $t1 = [System.Drawing.PointF[]]@(
            (New-Object System.Drawing.PointF(($x0 + 4),  ($y0 + 26))),
            (New-Object System.Drawing.PointF(($x0 + 14), ($y0 + 6))),
            (New-Object System.Drawing.PointF(($x0 + 24), ($y0 + 26)))
        )
        # Downward interlocking triangle
        $t2 = [System.Drawing.PointF[]]@(
            (New-Object System.Drawing.PointF(($x0 + 18), ($y0 + 6))),
            (New-Object System.Drawing.PointF(($x0 + 30), ($y0 + 6))),
            (New-Object System.Drawing.PointF(($x0 + 24), ($y0 + 20)))
        )
        $g.FillPolygon($holeBrush, $t1)
        $g.FillPolygon($holeBrush, $t2)
    }
}
$holeBrush.Dispose()
Save-Png $bmp $g "ac_grille_tri.png"

# ==============================================================================
# 3. roof_hatch_decal.png (512 x 256 green "Sortie de secours / مخرج طوارئ")
# ==============================================================================
$bmp, $g = New-Canvas24 512 256 ([System.Drawing.Color]::FromArgb(14, 132, 68)) # emergency green
$whiteBr = [System.Drawing.Brushes]::White
$borderPen = New-Object System.Drawing.Pen([System.Drawing.Color]::White, 10)
$g.DrawRectangle($borderPen, 14, 14, 484, 228)
$borderPen.Dispose()

$AR_EXIT = U "\u0645\u062e\u0631\u062c \u0637\u0648\u0627\u0631\u0626"
$fAr = New-Object System.Drawing.Font("Segoe UI", 64, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fEn = New-Object System.Drawing.Font("Arial", 34, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$sfRtl = New-Object System.Drawing.StringFormat
$sfRtl.FormatFlags = [System.Drawing.StringFormatFlags]::DirectionRightToLeft -bor [System.Drawing.StringFormatFlags]::NoWrap
$sfRtl.Alignment = [System.Drawing.StringAlignment]::Center
$sfRtl.LineAlignment = [System.Drawing.StringAlignment]::Center

$sfLtr = New-Object System.Drawing.StringFormat
$sfLtr.Alignment = [System.Drawing.StringAlignment]::Center
$sfLtr.LineAlignment = [System.Drawing.StringAlignment]::Center

$g.DrawString($AR_EXIT, $fAr, $whiteBr, (New-Object System.Drawing.RectangleF(24, 28, 464, 110)), $sfRtl)
$g.DrawString("EMERGENCY EXIT / SORTIE DE SECOURS", $fEn, $whiteBr, (New-Object System.Drawing.RectangleF(24, 148, 464, 78)), $sfLtr)
$fAr.Dispose(); $fEn.Dispose(); $sfRtl.Dispose(); $sfLtr.Dispose()
Save-Png $bmp $g "roof_hatch_decal.png"

# ==============================================================================
# 4. ac_duct_vents.png (1024 x 512 — 5x5 clusters of rounded-rect AC louver slots)
# ==============================================================================
$bmp, $g = New-Canvas24 1024 512 ([System.Drawing.Color]::FromArgb(196, 200, 204)) # #C4C8CC
$slotBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(46, 50, 54))
$rimPen    = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(158, 162, 166), 3)

# 2 rhythmic 5x5 louver cluster banks per tile (seamless horizontal repeat along bus Y)
foreach ($bankX in @(88, 600)) {
    # Subtle recessed border frame around each 5x5 cluster
    $g.DrawRectangle($rimPen, ($bankX - 18), 118, 368, 276)
    for ($row = 0; $row -lt 5; $row++) {
        $sy = 136 + $row * 52
        for ($col = 0; $col -lt 5; $col++) {
            $sx = $bankX + $col * 68
            # Rounded-rectangle / oval louver slot (52 x 26 px)
            $g.FillEllipse($slotBrush, $sx, $sy, 22, 24)
            $g.FillEllipse($slotBrush, ($sx + 30), $sy, 22, 24)
            $g.FillRectangle($slotBrush, ($sx + 11), $sy, 30, 24)
        }
    }
}
$slotBrush.Dispose(); $rimPen.Dispose()
Save-Png $bmp $g "ac_duct_vents.png"

# ==============================================================================
# 5. ac_ceiling_perf.png (512 x 256 — fine continuous perforated ceiling vent strips)
# ==============================================================================
$bmp, $g = New-Canvas24 512 256 ([System.Drawing.Color]::FromArgb(224, 226, 224))
$perfBr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(52, 56, 60))
for ($r = 0; $r -lt 6; $r++) {
    $py = 34 + $r * 34
    for ($c = 0; $c -lt 16; $c++) {
        $px = 8 + $c * 32
        $g.FillRectangle($perfBr, $px, $py, 18, 10)
    }
}
$perfBr.Dispose()
Save-Png $bmp $g "ac_ceiling_perf.png"

Write-Host "ALL INTERIOR CABIN TEXTURES GENERATED!"
