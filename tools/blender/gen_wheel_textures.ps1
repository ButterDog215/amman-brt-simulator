Add-Type -AssemblyName System.Drawing

$outDir = "C:\BRT Project\assets\textures\wheels"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function New-Img([int]$w, [int]$h, [System.Drawing.Color]$bg) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.Clear($bg)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    return @($bmp, $g)
}

function Save-Img($bmp, $g, [string]$name) {
    $path = Join-Path $outDir $name
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
    Write-Host "Saved $name"
}

# Helper: draw a circular arc ribbon (cartouche) between degStart and degEnd (0 deg = 12 o'clock, clockwise)
function Draw-Cartouche($g, [float]$cx, [float]$cy, [float]$rMid, [float]$thickness, [float]$degStart, [float]$degEnd, [System.Drawing.Color]$fillCol, [System.Drawing.Color]$edgeCol, [float]$edgeW) {
    $penFill = New-Object System.Drawing.Pen($fillCol, $thickness)
    $penFill.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $penFill.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
    # GDI+ DrawArc angles: 0 deg = 3 o'clock, clockwise -> gdiDeg = clockDeg - 90
    $rect = New-Object System.Drawing.RectangleF(($cx - $rMid), ($cy - $rMid), ($rMid * 2.0), ($rMid * 2.0))
    $g.DrawArc($penFill, $rect, ($degStart - 90.0), ($degEnd - $degStart))
    $penFill.Dispose()
    if ($edgeW -gt 0.0) {
        $penEdge = New-Object System.Drawing.Pen($edgeCol, $edgeW)
        $rOut = $rMid + $thickness * 0.5
        $rIn  = $rMid - $thickness * 0.5
        $rectOut = New-Object System.Drawing.RectangleF(($cx - $rOut), ($cy - $rOut), ($rOut * 2.0), ($rOut * 2.0))
        $rectIn  = New-Object System.Drawing.RectangleF(($cx - $rIn),  ($cy - $rIn),  ($rIn * 2.0),  ($rIn * 2.0))
        $g.DrawArc($penEdge, $rectOut, ($degStart - 90.0), ($degEnd - $degStart))
        $g.DrawArc($penEdge, $rectIn,  ($degStart - 90.0), ($degEnd - $degStart))
        $penEdge.Dispose()
    }
}

# Helper: draw curved text along circle at radius $r, centered on $degCenter (0 = 12 o'clock, CW)
# $bottomUp = $true flips text on the bottom half so it reads left-to-right upright when viewed from outside!
function Draw-CurvedText($g, [string]$text, [System.Drawing.Font]$font, [System.Drawing.Brush]$brush, [float]$cx, [float]$cy, [float]$r, [float]$degCenter, [float]$degSpan, [bool]$bottomUp, [float]$shearX) {
    $n = $text.Length
    if ($n -le 0) { return }
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center

    # Measure character widths for proportional angular spacing
    $widths = @()
    $totalW = 0.0
    for ($i = 0; $i -lt $n; $i++) {
        $ch = $text.Substring($i, 1)
        if ($ch -eq " ") {
            $w = $font.Size * 0.42
        } else {
            $sz = $g.MeasureString($ch, $font, 200, $sf)
            $w = [Math]::Max($sz.Width * 0.66, $font.Size * 0.35)
        }
        $widths += $w
        $totalW += $w
    }

    $cur = 0.0
    for ($i = 0; $i -lt $n; $i++) {
        $ch = $text.Substring($i, 1)
        $w = $widths[$i]
        $frac = ($cur + $w * 0.5) / $totalW - 0.5
        $cur += $w

        if ($bottomUp) {
            # Bottom half: reads left-to-right going counter-clockwise (decreasing clock angle)
            $angDeg = $degCenter - $frac * $degSpan
            $rotDeg = $angDeg - 180.0
        } else {
            # Top half: reads left-to-right going clockwise (increasing clock angle)
            $angDeg = $degCenter + $frac * $degSpan
            $rotDeg = $angDeg
        }

        if ($ch -eq " ") { continue }

        $rad = ($angDeg - 90.0) * [Math]::PI / 180.0
        $px = $cx + $r * [Math]::Cos($rad)
        $py = $cy + $r * [Math]::Sin($rad)

        $state = $g.Save()
        $g.TranslateTransform($px, $py)
        $g.RotateTransform($rotDeg)
        if ($shearX -ne 0.0) {
            $m = New-Object System.Drawing.Drawing2D.Matrix
            $m.Shear($shearX, 0.0)
            $g.MultiplyTransform($m)
            $m.Dispose()
        }
        $g.DrawString($ch, $font, $brush, 0.0, 0.0, $sf)
        $g.Restore($state)
    }
    $sf.Dispose()
}

# Helper: draw recognizable waving Michelin Man (Bibendum) upper-body bust at angle $degPos (0 = 12 o'clock)
# Local coords: +u = right toward 'M', +v = radially outward/up (mapped to GDI+ y = -v)
function Draw-Bibendum($g, [float]$cx, [float]$cy, [float]$r, [float]$degPos, [System.Drawing.Color]$fillCol, [System.Drawing.Color]$creaseCol) {
    $rad = ($degPos - 90.0) * [Math]::PI / 180.0
    $px = $cx + $r * [Math]::Cos($rad)
    $py = $cy + $r * [Math]::Sin($rad)

    $fillBr   = New-Object System.Drawing.SolidBrush($fillCol)
    $creaseBr = New-Object System.Drawing.SolidBrush($creaseCol)
    $creasePen = New-Object System.Drawing.Pen($creaseCol, 3.8)
    $creasePen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $creasePen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $creasePen.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round

    $state = $g.Save()
    $g.TranslateTransform($px, $py)
    $g.RotateTransform($degPos)

    # Helper to draw an outlined puff centered at (u, v) with optional tilt
    $drawPuff = {
        param([float]$u, [float]$v, [float]$w, [float]$h, [float]$rot)
        $st = $g.Save()
        $g.TranslateTransform($u, -$v)
        if ($rot -ne 0.0) { $g.RotateTransform($rot) }
        $g.FillEllipse($fillBr, (-$w * 0.5), (-$h * 0.5), $w, $h)
        $g.DrawEllipse($creasePen, (-$w * 0.5), (-$h * 0.5), $w, $h)
        $g.Restore($st)
    }

    # 1. Broad Segmented Chest & Shoulders (back-to-front)
    & $drawPuff  38.0 -22.0 24.0 26.0  12.0   # Right-side shoulder puff
    & $drawPuff   8.0 -28.0 74.0 32.0   0.0   # Lower wide rounded torso roll
    & $drawPuff  10.0 -10.0 64.0 28.0   0.0   # Upper chest/shoulder roll

    # 2. Segmented Waving Left-Side Arm (4 tilted tire-ring puffs marching up-left!)
    & $drawPuff -18.0 -14.0 22.0 15.0  42.0
    & $drawPuff -27.0  -5.0 22.0 15.0  46.0
    & $drawPuff -35.0   5.0 21.0 14.0  52.0
    & $drawPuff -42.0  15.0 20.0 14.0  56.0

    # Open Waving Hand at (-46, +32): 4 fingers + thumb + rounded palm
    $stH = $g.Save()
    $g.TranslateTransform(-46.0, -30.0)
    $g.RotateTransform(-16.0)
    # 4 close vertical fingers
    foreach ($fx in @(-9.0, -4.0, 1.0, 6.0)) {
        $g.FillEllipse($fillBr,   ($fx - 2.6), -18.0, 5.2, 16.0)
        $g.DrawEllipse($creasePen, ($fx - 2.6), -18.0, 5.2, 16.0)
    }
    # Outward-pointing thumb on right side of waving hand
    $stT = $g.Save()
    $g.TranslateTransform(10.0, -4.0)
    $g.RotateTransform(38.0)
    $g.FillEllipse($fillBr,   -3.0, -8.5, 6.0, 13.0)
    $g.DrawEllipse($creasePen, -3.0, -8.5, 6.0, 13.0)
    $g.Restore($stT)
    # Rounded palm
    $g.FillEllipse($fillBr,   -11.5, -6.0, 23.0, 17.0)
    $g.DrawEllipse($creasePen, -11.5, -6.0, 23.0, 17.0)
    $g.Restore($stH)

    # 3. Iconic Round Head with Top Crown Dimple & Cheerful Face
    & $drawPuff  10.0  35.0 11.0  9.0   0.0   # Signature top crown bump
    & $drawPuff  10.0  22.0 32.0 28.0   0.0   # Upper head dome
    & $drawPuff  10.0  12.0 42.0 26.0   0.0   # Lower cheeks
    # Blend inner head fill cleanly so dome + cheeks read as one plump face
    $g.FillEllipse($fillBr, (10.0 - 14.0), -(21.0 + 11.0), 28.0, 22.0)

    # Face Details: Two crisp vertical oval eyes + tiny catchlights + cheerful curved smile
    $g.FillEllipse($creaseBr, (4.0  - 2.8), -(20.0 + 4.8), 5.6, 9.6)
    $g.FillEllipse($creaseBr, (16.0 - 2.8), -(20.0 + 4.8), 5.6, 9.6)
    $g.FillEllipse($fillBr,   (4.8  - 1.0), -(22.0 + 1.0), 2.0, 2.0)
    $g.FillEllipse($fillBr,   (16.8 - 1.0), -(22.0 + 1.0), 2.0, 2.0)
    $smilePen = New-Object System.Drawing.Pen($creaseCol, 3.2)
    $smilePen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $smilePen.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
    $g.DrawBezier($smilePen, 1.5, -10.5, 6.0, -6.0, 14.0, -6.0, 18.5, -10.5)
    $smilePen.Dispose()

    $g.Restore($state)
    $fillBr.Dispose(); $creaseBr.Dispose(); $creasePen.Dispose()
}

# ==============================================================================
# 1. SIDEWALL DIFFUSE (2048x2048) & BUMP (2048x2048)
# ==============================================================================
$cBgDiff    = [System.Drawing.Color]::FromArgb(28, 30, 33)    # #1C1E21
$cBgBump    = [System.Drawing.Color]::FromArgb(128, 128, 128) # #808080

$bmpD, $gD = New-Img 2048 2048 $cBgDiff
$bmpB, $gB = New-Img 2048 2048 $cBgBump

$cx = 1024.0; $cy = 1024.0

# Subtle radial rubber tonal bands
$pDarkD = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(20, 22, 25), 54)
$pDarkB = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(108, 108, 108), 54)
$gD.DrawEllipse($pDarkD, ($cx - 965), ($cy - 965), 1930, 1930)
$gB.DrawEllipse($pDarkB, ($cx - 965), ($cy - 965), 1930, 1930)
$pDarkD.Dispose(); $pDarkB.Dispose()

# 72 circumferential shoulder lug notches along r = 935..992 px
$pLugD = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(15, 16, 18), 11)
$pLugB = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(72, 72, 72), 11)
for ($i = 0; $i -lt 72; $i++) {
    $a = ($i * 5.0) * [Math]::PI / 180.0
    $x1 = $cx + 932.0 * [Math]::Cos($a); $y1 = $cy + 932.0 * [Math]::Sin($a)
    $x2 = $cx + 995.0 * [Math]::Cos($a); $y2 = $cy + 995.0 * [Math]::Sin($a)
    $gD.DrawLine($pLugD, $x1, $y1, $x2, $y2)
    $gB.DrawLine($pLugB, $x1, $y1, $x2, $y2)
}
$pLugD.Dispose(); $pLugB.Dispose()

# Two thin molded concentric sidewall contour rings at r = 890 px and r = 640 px
foreach ($rr in @(890.0, 640.0, 608.0)) {
    $pRingD = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(44, 47, 52), 5)
    $pRingB = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(172, 172, 172), 5)
    $gD.DrawEllipse($pRingD, ($cx - $rr), ($cy - $rr), ($rr * 2.0), ($rr * 2.0))
    $gB.DrawEllipse($pRingB, ($cx - $rr), ($cy - $rr), ($rr * 2.0), ($rr * 2.0))
    $pRingD.Dispose(); $pRingB.Dispose()
}

# 3 Recessed Circular Sidewall Wear-Indicator Dimples (r=16 px) at r=845 px, angles 45, 165, 285 deg
$bDimpleRingD = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(52, 56, 61))
$bDimpleCoreD = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(10, 11, 13))
$bDimpleRingB = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(178, 178, 178))
$bDimpleCoreB = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(42, 42, 42))
foreach ($deg in @(45.0, 165.0, 285.0)) {
    $rad = ($deg - 90.0) * [Math]::PI / 180.0
    $dx = $cx + 845.0 * [Math]::Cos($rad)
    $dy = $cy + 845.0 * [Math]::Sin($rad)
    $gD.FillEllipse($bDimpleRingD, ($dx - 21), ($dy - 21), 42, 42)
    $gD.FillEllipse($bDimpleCoreD, ($dx - 15), ($dy - 15), 30, 30)
    $gB.FillEllipse($bDimpleRingB, ($dx - 21), ($dy - 21), 42, 42)
    $gB.FillEllipse($bDimpleCoreB, ($dx - 15), ($dy - 15), 30, 30)
}
$bDimpleRingD.Dispose(); $bDimpleCoreD.Dispose(); $bDimpleRingB.Dispose(); $bDimpleCoreB.Dispose()

# Raised Dark-Satin Cartouches (#282B30 diffuse, #A6A6A6 bump)
$cCartD = [System.Drawing.Color]::FromArgb(40, 43, 48)
$cCartE = [System.Drawing.Color]::FromArgb(56, 60, 66)
$cCartB = [System.Drawing.Color]::FromArgb(162, 162, 162)
$cCartBE = [System.Drawing.Color]::FromArgb(186, 186, 186)

# Top 12 o'clock (-41..+38), Lower-Right 4 o'clock (+95..+155), Lower-Left 8 o'clock (-155..-95)
Draw-Cartouche $gD $cx $cy 798 96 -41 38  $cCartD $cCartE 3
Draw-Cartouche $gB $cx $cy 798 96 -41 38  $cCartB $cCartBE 3

Draw-Cartouche $gD $cx $cy 792 84  95 155 $cCartD $cCartE 3
Draw-Cartouche $gB $cx $cy 792 84  95 155 $cCartB $cCartBE 3

Draw-Cartouche $gD $cx $cy 792 84 -155 -95 $cCartD $cCartE 3
Draw-Cartouche $gB $cx $cy 792 84 -155 -95 $cCartB $cCartBE 3

# Molded Rubber Text Brushes (#555A62 diffuse for crisp legibility without looking painted white; #DFDFDF bump)
$bTxtD = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(88, 93, 100))
$bSubD = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(68, 72, 78))
$bTxtB = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(224, 224, 224))
$bSubB = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(196, 196, 196))

$fBig   = New-Object System.Drawing.Font("Arial Black", 74, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fMed   = New-Object System.Drawing.Font("Arial Black", 62, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fSize  = New-Object System.Drawing.Font("Arial",       58, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fSmall = New-Object System.Drawing.Font("Arial",       26, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fMicro = New-Object System.Drawing.Font("Arial",       20, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

# TOP (12 o'clock): Waving Michelin Man (Bibendum) bust at -31 deg + bold slanted "MICHELIN" across -18..+32 deg
Draw-Bibendum $gD $cx $cy 796 -31.0 ([System.Drawing.Color]::FromArgb(82, 86, 92)) ([System.Drawing.Color]::FromArgb(21, 23, 26))
Draw-Bibendum $gB $cx $cy 796 -31.0 ([System.Drawing.Color]::FromArgb(220, 220, 220)) ([System.Drawing.Color]::FromArgb(48, 48, 48))
Draw-CurvedText $gD "MICHELIN" $fBig $bTxtD $cx $cy 798  7.0 54.0 $false -0.18
Draw-CurvedText $gB "MICHELIN" $fBig $bTxtB $cx $cy 798  7.0 54.0 $false -0.18

# LOWER-RIGHT (4 o'clock, +95..+155 -> center +125 deg): "X INCITY" + "REGROOVABLE   TUBELESS   RADIAL"
Draw-CurvedText $gD "X INCITY" $fMed $bTxtD $cx $cy 792 125.0 48.0 $true -0.16
Draw-CurvedText $gB "X INCITY" $fMed $bTxtB $cx $cy 792 125.0 48.0 $true -0.16
Draw-CurvedText $gD "REGROOVABLE   TUBELESS   RADIAL" $fSmall $bSubD $cx $cy 702 125.0 56.0 $true 0.0
Draw-CurvedText $gB "REGROOVABLE   TUBELESS   RADIAL" $fSmall $bSubB $cx $cy 702 125.0 56.0 $true 0.0

# LOWER-LEFT (8 o'clock, -155..-95 -> center -125 deg): "Z  275/70 R 22.5"
Draw-CurvedText $gD "Z  275/70 R 22.5" $fSize $bTxtD $cx $cy 792 -125.0 54.0 $true -0.12
Draw-CurvedText $gB "Z  275/70 R 22.5" $fSize $bTxtB $cx $cy 792 -125.0 54.0 $true -0.12

# Technical micro-text at 3 o'clock (+68 deg) & 9 o'clock (-68 deg)
Draw-CurvedText $gD "MAX LOAD SINGLE 3150 KG / DUAL 2900 KG" $fMicro $bSubD $cx $cy 738  67.0 38.0 $false 0.0
Draw-CurvedText $gB "MAX LOAD SINGLE 3150 KG / DUAL 2900 KG" $fMicro $bSubB $cx $cy 738  67.0 38.0 $false 0.0
Draw-CurvedText $gD "TUBELESS RADIAL   STEEL BELTED   E2"    $fMicro $bSubD $cx $cy 738 -67.0 38.0 $false 0.0
Draw-CurvedText $gB "TUBELESS RADIAL   STEEL BELTED   E2"    $fMicro $bSubB $cx $cy 738 -67.0 38.0 $false 0.0

$fBig.Dispose(); $fMed.Dispose(); $fSize.Dispose(); $fSmall.Dispose(); $fMicro.Dispose()
$bTxtD.Dispose(); $bSubD.Dispose(); $bTxtB.Dispose(); $bSubB.Dispose()

Save-Img $bmpD $gD "tire_michelin_incity_sidewall.png"
Save-Img $bmpB $gB "tire_michelin_incity_sidewall_bump.png"

# ==============================================================================
# 2. SEAMLESS TREAD DIFFUSE (1024x1024) & BUMP (1024x1024)
#    5 longitudinal ribs separated by 4 deep zigzag/stepped water grooves
# ==============================================================================
$cRubD = [System.Drawing.Color]::FromArgb(34, 36, 40)    # #222428
$cRubB = [System.Drawing.Color]::FromArgb(205, 205, 205) # raised rubber block

$bmpTD, $gTD = New-Img 1024 1024 $cRubD
$bmpTB, $gTB = New-Img 1024 1024 $cRubB

$pGrooveD = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(11, 12, 14), 34)
$pGrooveB = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(18, 18, 18), 34)
$pGrooveD.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Miter
$pGrooveB.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Miter

# 4 zigzag circumferential grooves along V (y = 0..1024, 8 seamless repeats -> period = 128 px)
$grooveXs = @(210.0, 412.0, 612.0, 814.0)
foreach ($gx in $grooveXs) {
    $pts = @()
    for ($k = 0; $k -le 16; $k++) {
        $yy = $k * 64.0
        $off = if (($k % 2) -eq 0) { -10.0 } else { 10.0 }
        $pts += (New-Object System.Drawing.PointF(($gx + $off), $yy))
    }
    $arr = [System.Drawing.PointF[]]$pts
    $gTD.DrawLines($pGrooveD, $arr)
    $gTB.DrawLines($pGrooveB, $arr)
}
$pGrooveD.Dispose(); $pGrooveB.Dispose()

# Transverse shoulder sipes (left x=0..185, right x=839..1024) + staggered center-rib micro-sipes
$pSipeD = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(15, 16, 19), 9)
$pSipeB = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(65, 65, 65), 9)
$pMicroD = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(18, 20, 23), 5)
$pMicroB = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(95, 95, 95), 5)

for ($k = 0; $k -lt 16; $k++) {
    $y0 = $k * 64.0 + 16.0
    # Left shoulder sipe
    $gTD.DrawLine($pSipeD, 0.0, $y0, 178.0, ($y0 + 18.0))
    $gTB.DrawLine($pSipeB, 0.0, $y0, 178.0, ($y0 + 18.0))
    # Right shoulder sipe
    $gTD.DrawLine($pSipeD, 1024.0, ($y0 + 32.0), 846.0, ($y0 + 14.0))
    $gTB.DrawLine($pSipeB, 1024.0, ($y0 + 32.0), 846.0, ($y0 + 14.0))
    # Inner ribs micro-sipes
    $gTD.DrawLine($pMicroD, 238.0, ($y0 + 8.0),  382.0, ($y0 + 26.0))
    $gTB.DrawLine($pMicroB, 238.0, ($y0 + 8.0),  382.0, ($y0 + 26.0))
    $gTD.DrawLine($pMicroD, 442.0, ($y0 + 28.0), 582.0, ($y0 + 10.0))
    $gTB.DrawLine($pMicroB, 442.0, ($y0 + 28.0), 582.0, ($y0 + 10.0))
    $gTD.DrawLine($pMicroD, 642.0, ($y0 + 12.0), 784.0, ($y0 + 30.0))
    $gTB.DrawLine($pMicroB, 642.0, ($y0 + 12.0), 784.0, ($y0 + 30.0))
}
$pSipeD.Dispose(); $pSipeB.Dispose(); $pMicroD.Dispose(); $pMicroB.Dispose()

Save-Img $bmpTD $gTD "tire_michelin_incity_tread.png"
Save-Img $bmpTB $gTB "tire_michelin_incity_tread_bump.png"
Write-Host "ALL MICHELIN X INCITY Z WHEEL TEXTURES GENERATED!"
