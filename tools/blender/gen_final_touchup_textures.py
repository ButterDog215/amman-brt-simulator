"""Generate all M2.4 textures (Cold & Dark validator face, ceramic frit dot-matrix, bilingual cabin stickers).

Outputs (ALL Cold & Dark / Emission = 0.0):
  - assets/textures/cockpit/validator_front_cold_dark.png   (512 x 768)
  - assets/textures/exterior/window_frit_dots.png           (1024 x 1024 RGBA)
  - assets/textures/cabin/sticker_wheelchair_bay.png        (512 x 512 RGBA)
  - assets/textures/cabin/sticker_wheelchair_floor.png      (512 x 512 RGBA)
  - assets/textures/cabin/sticker_priority_seat.png         (512 x 512 RGBA)
  - assets/textures/cabin/sticker_emergency_exit.png        (512 x 256 RGBA)
  - assets/textures/cabin/sticker_safety_hammer.png         (512 x 256 RGBA)
  - assets/textures/cabin/sticker_cabin_rules.png           (1024 x 384 RGBA)
"""

import os
import subprocess
import tempfile

BASE = r"C:\BRT Project\assets\textures"
OUT_VALIDATOR = os.path.join(BASE, "cockpit", "validator_front_cold_dark.png")
OUT_FRIT      = os.path.join(BASE, "exterior", "window_frit_dots.png")
CABIN_DIR     = os.path.join(BASE, "cabin")
OUT_WC_BAY    = os.path.join(CABIN_DIR, "sticker_wheelchair_bay.png")
OUT_WC_FLOOR  = os.path.join(CABIN_DIR, "sticker_wheelchair_floor.png")
OUT_PRIORITY  = os.path.join(CABIN_DIR, "sticker_priority_seat.png")
OUT_EMG_EXIT  = os.path.join(CABIN_DIR, "sticker_emergency_exit.png")
OUT_HAMMER    = os.path.join(CABIN_DIR, "sticker_safety_hammer.png")
OUT_RULES     = os.path.join(CABIN_DIR, "sticker_cabin_rules.png")

PS_SCRIPT = r'''
param(
    [string]$OutValidator,
    [string]$OutFrit,
    [string]$OutWcBay,
    [string]$OutWcFloor,
    [string]$OutPriority,
    [string]$OutEmgExit,
    [string]$OutHammer,
    [string]$OutRules
)
Add-Type -AssemblyName System.Drawing

function Ensure-Dir([string]$p) {
    $d = [System.IO.Path]::GetDirectoryName($p)
    if (!(Test-Path $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
}

function New-Canvas([int]$w, [int]$h) {
    $b = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($b)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.Clear([System.Drawing.Color]::Transparent)
    return @($b, $g)
}

function RoundedRectPath([float]$x, [float]$y, [float]$w, [float]$h, [float]$r) {
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2.0
    $path.AddArc($x, $y, $d, $d, 180, 90)
    $path.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $path.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $path.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $path.CloseFigure()
    return $path
}

$sfC = New-Object System.Drawing.StringFormat
$sfC.Alignment = [System.Drawing.StringAlignment]::Center
$sfC.LineAlignment = [System.Drawing.StringAlignment]::Center

$sfRTL = New-Object System.Drawing.StringFormat([System.Drawing.StringFormatFlags]::DirectionRightToLeft)
$sfRTL.Alignment = [System.Drawing.StringAlignment]::Center
$sfRTL.LineAlignment = [System.Drawing.StringAlignment]::Center

# ==============================================================================
# 1. VALIDATOR FRONT COLD & DARK (512 x 768)
# ==============================================================================
Ensure-Dir $OutValidator
$c = New-Canvas 512 768; $bmp = $c[0]; $g = $c[1]
$g.Clear([System.Drawing.Color]::FromArgb(255, 12, 14, 17))

# Subtle satin outer glass border highlight
$pBorder = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 32, 36, 44), 6.0)
$pathOut = RoundedRectPath 8 8 496 752 28
$g.DrawPath($pBorder, $pathOut)
$pBorder.Dispose(); $pathOut.Dispose()

# Top bar: 4 recessed unlit dark-gray status LED pills (#262A30)
$brLedOff = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 38, 42, 48))
$pLedRim  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 22, 25, 30), 2.5)
foreach ($lx in @(112, 186, 260, 334)) {
    $lp = RoundedRectPath $lx 42 54 16 8
    $g.FillPath($brLedOff, $lp)
    $g.DrawPath($pLedRim, $lp)
    $lp.Dispose()
}
$brLedOff.Dispose(); $pLedRim.Dispose()

# Upper display window: powered-off dark charcoal-slate LCD glass (#101318)
$brLcd = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 16, 19, 24))
$pLcd  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 28, 32, 40), 3.0)
$g.FillRectangle($brLcd, 50, 92, 412, 296)
$g.DrawRectangle($pLcd, 50, 92, 412, 296)
$brLcd.Dispose(); $pLcd.Dispose()

# Middle QR scanner bay: recessed dark optical window (#080A0C) + 2 unlit dark smoked-blue bars (#1B2430)
$brQr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 8, 10, 12))
$pQr  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 34, 38, 46), 3.0)
$qrPath = RoundedRectPath 140 426 232 108 14
$g.FillPath($brQr, $qrPath)
$g.DrawPath($pQr, $qrPath)
$qrPath.Dispose(); $brQr.Dispose(); $pQr.Dispose()

# Inner camera lens ring inside QR bay (subtle dark gray)
$pLens = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 26, 30, 36), 3.0)
$g.DrawEllipse($pLens, 232, 456, 48, 48)
$pLens.Dispose()

# Twin unlit vertical smoked-blue LED slits flanking QR bay (#1B2430)
$brSlit = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 27, 36, 48))
foreach ($sx in @(96, 402)) {
    $sp = RoundedRectPath $sx 442 14 76 6
    $g.FillPath($brSlit, $sp)
    $sp.Dispose()
}
$brSlit.Dispose()

# Lower NFC tap zone: subtle circular ring + unlit light-gray contactless waves + hand/card icon (#8C939E)
$colNfc = [System.Drawing.Color]::FromArgb(255, 140, 147, 158)
$pNfcRing = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(95, 140, 147, 158), 3.0)
$g.DrawEllipse($pNfcRing, 166, 566, 180, 160)
$pNfcRing.Dispose()

$pNfc = New-Object System.Drawing.Pen($colNfc, 6.0)
$pNfc.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$pNfc.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
# 4 curved NFC waves on right side of card
foreach ($r in @(22, 38, 54, 70)) {
    $g.DrawArc($pNfc, [float](248 - $r), [float](646 - $r), [float](2*$r), [float](2*$r), -42.0, 84.0)
}
# Stylized card + hand holding it on left side
$pCard = New-Object System.Drawing.Pen($colNfc, 4.5)
$cp = RoundedRectPath 194 614 58 38 6
$g.DrawPath($pCard, $cp)
$cp.Dispose()
# Chip square on card
$g.DrawRectangle($pCard, 204, 624, 14, 10)
# Thumb / fingers outline below card
$g.DrawArc($pCard, 198, 650, 44, 34, 15, 160)
$g.DrawLine($pCard, 206, 652, 206, 672)
$pCard.Dispose(); $pNfc.Dispose()

$bmp.Save($OutValidator, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ==============================================================================
# 2. CERAMIC FRIT DOT-MATRIX FADE (1024 x 1024 RGBA)
# v_blender = 0 -> bottom (py = H-1) = solid ceramic black edge
# v_blender = 1 -> top    (py = 0)   = 100% transparent clear glass
# ==============================================================================
Ensure-Dir $OutFrit
$c = New-Canvas 1024 1024; $bmp = $c[0]; $g = $c[1]
$brFrit = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 7, 8, 10))

# Solid ceramic black band at bottom: v in [0.00, 0.28] -> py in [737, 1024]
$ySolid = [int][Math]::Round(1024 * (1.0 - 0.28))
$g.FillRectangle($brFrit, 0, $ySolid, 1024, 1024 - $ySolid)

# 6 staggered hexagonal rows of crisp shrinking circular dots in v in [0.28, 0.92]
$cols = 16
$pitchX = 1024.0 / $cols  # 64 px exact seamless horizontal wrap!
$rowFracs = @(0.92, 0.76, 0.60, 0.45, 0.30, 0.18)
$vStart = 0.325
$vStep  = 0.105

for ($r = 0; $r -lt $rowFracs.Length; $r++) {
    $vPos = $vStart + $r * $vStep
    $cy = (1.0 - $vPos) * 1024.0
    $diam = $pitchX * $rowFracs[$r]
    $rad  = $diam * 0.5
    $xOff = if ($r % 2 -eq 1) { $pitchX * 0.5 } else { 0.0 }
    # Draw -1..cols+1 so wrapped dots at x=0 / x=1024 are 100% seamless!
    for ($col = -1; $col -le $cols; $col++) {
        $cx = $col * $pitchX + $xOff
        $g.FillEllipse($brFrit, [float]($cx - $rad), [float]($cy - $rad), [float]$diam, [float]$diam)
    }
}
$brFrit.Dispose()
$bmp.Save($OutFrit, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# Common sticker brushes/pens
$colBlue  = [System.Drawing.Color]::FromArgb(255, 0, 85, 165)
$colRed   = [System.Drawing.Color]::FromArgb(255, 185, 24, 28)
$colGreen = [System.Drawing.Color]::FromArgb(255, 12, 128, 64)
$colWhite = [System.Drawing.Color]::FromArgb(255, 245, 247, 250)
$colDark  = [System.Drawing.Color]::FromArgb(255, 24, 28, 34)

$brBlue  = New-Object System.Drawing.SolidBrush($colBlue)
$brRed   = New-Object System.Drawing.SolidBrush($colRed)
$brGreen = New-Object System.Drawing.SolidBrush($colGreen)
$brWhite = New-Object System.Drawing.SolidBrush($colWhite)
$brDark  = New-Object System.Drawing.SolidBrush($colDark)

function Draw-WheelchairIcon($g, [float]$cx, [float]$cy, [float]$sc, $color) {
    $p = New-Object System.Drawing.Pen($color, [float](12.0 * $sc))
    $p.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $p.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
    $p.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $br = New-Object System.Drawing.SolidBrush($color)
    # Head
    $g.FillEllipse($br, [float]($cx - 18*$sc), [float]($cy - 92*$sc), [float](30*$sc), [float](30*$sc))
    # Back + seat + leg
    $g.DrawLine($p, [float]($cx - 6*$sc), [float]($cy - 54*$sc), [float]($cx - 2*$sc), [float]($cy + 12*$sc))
    $g.DrawLine($p, [float]($cx - 2*$sc), [float]($cy + 12*$sc), [float]($cx + 52*$sc), [float]($cy + 12*$sc))
    $g.DrawLine($p, [float]($cx + 52*$sc), [float]($cy + 12*$sc), [float]($cx + 72*$sc), [float]($cy + 68*$sc))
    $g.DrawLine($p, [float]($cx + 72*$sc), [float]($cy + 68*$sc), [float]($cx + 88*$sc), [float]($cy + 62*$sc))
    # Armrest
    $g.DrawLine($p, [float]($cx - 4*$sc), [float]($cy - 22*$sc), [float]($cx + 38*$sc), [float]($cy - 22*$sc))
    # Big wheel arc
    $g.DrawArc($p, [float]($cx - 64*$sc), [float]($cy - 8*$sc), [float](96*$sc), [float](96*$sc), 30.0, 260.0)
    $p.Dispose(); $br.Dispose()
}

function Draw-StrollerIcon($g, [float]$cx, [float]$cy, [float]$sc, $color) {
    $p = New-Object System.Drawing.Pen($color, [float](10.0 * $sc))
    $p.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $p.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
    $br = New-Object System.Drawing.SolidBrush($color)
    # Canopy + basket
    $g.FillPie($br, [float]($cx - 56*$sc), [float]($cy - 68*$sc), [float](88*$sc), [float](88*$sc), 180.0, 90.0)
    $g.FillRectangle($br, [float]($cx - 52*$sc), [float]($cy - 24*$sc), [float](98*$sc), [float](44*$sc))
    # Handle
    $g.DrawLine($p, [float]($cx - 52*$sc), [float]($cy - 22*$sc), [float]($cx - 72*$sc), [float]($cy - 66*$sc))
    $g.DrawLine($p, [float]($cx - 72*$sc), [float]($cy - 66*$sc), [float]($cx - 88*$sc), [float]($cy - 66*$sc))
    # Legs + wheels
    $g.DrawLine($p, [float]($cx - 32*$sc), [float]($cy + 20*$sc), [float]($cx - 46*$sc), [float]($cy + 56*$sc))
    $g.DrawLine($p, [float]($cx + 26*$sc), [float]($cy + 20*$sc), [float]($cx + 42*$sc), [float]($cy + 56*$sc))
    $g.FillEllipse($br, [float]($cx - 60*$sc), [float]($cy + 54*$sc), [float](28*$sc), [float](28*$sc))
    $g.FillEllipse($br, [float]($cx + 28*$sc), [float]($cy + 54*$sc), [float](28*$sc), [float](28*$sc))
    $p.Dispose(); $br.Dispose()
}

# ==============================================================================
# 3. WHEELCHAIR & STROLLER WALL PLACARD (512 x 512 RGBA)
# ==============================================================================
Ensure-Dir $OutWcBay
$c = New-Canvas 512 512; $bmp = $c[0]; $g = $c[1]
$rp = RoundedRectPath 14 14 484 484 44
$g.FillPath($brBlue, $rp)
$pW = New-Object System.Drawing.Pen($colWhite, 10.0)
$rpIn = RoundedRectPath 26 26 460 460 34
$g.DrawPath($pW, $rpIn)
$rp.Dispose(); $rpIn.Dispose(); $pW.Dispose()

Draw-WheelchairIcon $g 158 185 0.95 $colWhite
Draw-StrollerIcon   $g 365 190 0.88 $colWhite

$fAr1 = New-Object System.Drawing.Font("Tahoma", 31, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fEn1 = New-Object System.Drawing.Font("Segoe UI", 24, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$arWc = ([char]0x0645)+([char]0x0633)+([char]0x0627)+([char]0x062D)+([char]0x0629)+" "+([char]0x0645)+([char]0x062E)+([char]0x0635)+([char]0x0635)+([char]0x0629)+" "+([char]0x0644)+([char]0x0644)+([char]0x0643)+([char]0x0631)+([char]0x0627)+([char]0x0633)+([char]0x064A)+" "+([char]0x0627)+([char]0x0644)+([char]0x0645)+([char]0x062A)+([char]0x062D)+([char]0x0631)+([char]0x0643)+([char]0x0629)
$g.DrawString($arWc, $fAr1, $brWhite, [float]256.0, [float]356.0, $sfRTL)
$g.DrawString("WHEELCHAIR & STROLLER", $fEn1, $brWhite, [float]256.0, [float]412.0, $sfC)
$g.DrawString("SPACE", $fEn1, $brWhite, [float]256.0, [float]444.0, $sfC)
$fAr1.Dispose(); $fEn1.Dispose()
$bmp.Save($OutWcBay, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ==============================================================================
# 4. WHEELCHAIR BAY FLOOR MARKING (512 x 512 RGBA)
# ==============================================================================
Ensure-Dir $OutWcFloor
$c = New-Canvas 512 512; $bmp = $c[0]; $g = $c[1]
$g.FillEllipse($brBlue, 16, 16, 480, 480)
$pW = New-Object System.Drawing.Pen($colWhite, 16.0)
$g.DrawEllipse($pW, 34, 34, 444, 444)
$pW.Dispose()
Draw-WheelchairIcon $g 248 258 1.55 $colWhite
$bmp.Save($OutWcFloor, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ==============================================================================
# 5. PRIORITY / ELDERLY SEATING CIRCULAR STICKER (512 x 512 RGBA)
# ==============================================================================
Ensure-Dir $OutPriority
$c = New-Canvas 512 512; $bmp = $c[0]; $g = $c[1]
$g.FillEllipse($brBlue, 18, 18, 476, 476)
$pW = New-Object System.Drawing.Pen($colWhite, 14.0)
$g.DrawEllipse($pW, 34, 34, 444, 444)
$pW.Dispose()

# Elderly with cane pictogram (crisp ISO transit silhouette)
$pP = New-Object System.Drawing.Pen($colWhite, 22.0)
$pP.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$pP.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
$pP.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$pCane = New-Object System.Drawing.Pen($colWhite, 11.0)
$pCane.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$pCane.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
# Head
$g.FillEllipse($brWhite, 238, 108, 56, 56)
# Slightly stooped torso
$g.DrawLine($pP, 250, 178, 224, 268)
# Legs walking
$g.DrawLine($pP, 224, 268, 188, 386)
$g.DrawLine($pP, 224, 268, 268, 386)
# Forward arm holding cane
$g.DrawLine($pP, 246, 196, 308, 254)
# Walking cane
$g.DrawArc($pCane, 294, 242, 34, 28, 180.0, 180.0)
$g.DrawLine($pCane, 328, 256, 328, 388)
$pP.Dispose(); $pCane.Dispose()
$bmp.Save($OutPriority, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ==============================================================================
# 6. EMERGENCY EXIT WINDOW STICKER (512 x 256 RGBA)
# ==============================================================================
Ensure-Dir $OutEmgExit
$c = New-Canvas 512 256; $bmp = $c[0]; $g = $c[1]
$rp = RoundedRectPath 8 8 496 240 20
$g.FillPath($brWhite, $rp)
$pR = New-Object System.Drawing.Pen($colRed, 8.0)
$g.DrawPath($pR, $rp)
$rp.Dispose(); $pR.Dispose()

# Left green ISO running-man exit box
$gp = RoundedRectPath 26 30 126 196 12
$g.FillPath($brGreen, $gp)
$gp.Dispose()
# White door frame + running man
$g.FillRectangle($brWhite, 42, 46, 56, 164)
$g.FillEllipse($brGreen, 86, 68, 22, 22)
$pRun = New-Object System.Drawing.Pen($colGreen, 11.0)
$pRun.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$pRun.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
$g.DrawLine($pRun, 92, 98, 82, 140)
$g.DrawLine($pRun, 82, 140, 62, 182)
$g.DrawLine($pRun, 82, 140, 110, 174)
$g.DrawLine($pRun, 88, 110, 64, 126)
$g.DrawLine($pRun, 88, 110, 114, 116)
$pRun.Dispose()

$fAr2 = New-Object System.Drawing.Font("Tahoma", 32, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fEn2 = New-Object System.Drawing.Font("Segoe UI", 26, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fEn2s = New-Object System.Drawing.Font("Segoe UI", 20, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$arEx = ([char]0x0645)+([char]0x062E)+([char]0x0631)+([char]0x062C)+" "+([char]0x0637)+([char]0x0648)+([char]0x0627)+([char]0x0631)+([char]0x0626)
$arBr = "("+([char]0x0627)+([char]0x0643)+([char]0x0633)+([char]0x0631)+" "+([char]0x0627)+([char]0x0644)+([char]0x0632)+([char]0x062C)+([char]0x0627)+([char]0x062C)+")"
$g.DrawString($arEx, $fAr2, $brRed, [float]328.0, [float]68.0, $sfRTL)
$g.DrawString($arBr, $fEn2, $brRed, [float]328.0, [float]112.0, $sfRTL)
$g.DrawString("EMERGENCY EXIT", $fEn2, $brRed, [float]328.0, [float]164.0, $sfC)
$g.DrawString("(BREAK THE GLASS)", $fEn2s, $brDark, [float]328.0, [float]202.0, $sfC)
$fAr2.Dispose(); $fEn2.Dispose(); $fEn2s.Dispose()
$bmp.Save($OutEmgExit, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ==============================================================================
# 7. SAFETY HAMMER COMPACT BLUE DECAL (512 x 256 RGBA)
# ==============================================================================
Ensure-Dir $OutHammer
$c = New-Canvas 512 256; $bmp = $c[0]; $g = $c[1]
$rp = RoundedRectPath 10 10 492 236 22
$g.FillPath($brBlue, $rp)
$pW = New-Object System.Drawing.Pen($colWhite, 8.0)
$g.DrawPath($pW, $rp)
$rp.Dispose(); $pW.Dispose()

# White hammer pictogram on left
$pH = New-Object System.Drawing.Pen($colWhite, 16.0)
$pH.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$pH.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
$g.DrawLine($pH, 92, 188, 92, 86)
$g.FillRectangle($brWhite, 52, 64, 80, 32)
$pH.Dispose()

$fAr3 = New-Object System.Drawing.Font("Tahoma", 36, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fEn3 = New-Object System.Drawing.Font("Segoe UI", 28, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$arHm = ([char]0x0645)+([char]0x0637)+([char]0x0631)+([char]0x0642)+([char]0x0629)+" "+([char]0x0627)+([char]0x0644)+([char]0x0633)+([char]0x0644)+([char]0x0627)+([char]0x0645)+([char]0x0629)
$g.DrawString($arHm, $fAr3, $brWhite, [float]318.0, [float]96.0, $sfRTL)
$g.DrawString("SAFETY HAMMER", $fEn3, $brWhite, [float]318.0, [float]168.0, $sfC)
$fAr3.Dispose(); $fEn3.Dispose()
$bmp.Save($OutHammer, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ==============================================================================
# 8. BILINGUAL CABIN RULES PROHIBITORY STRIP (1024 x 384 RGBA)
# ==============================================================================
Ensure-Dir $OutRules
$c = New-Canvas 1024 384; $bmp = $c[0]; $g = $c[1]
$rp = RoundedRectPath 10 10 1004 364 26
$g.FillPath($brWhite, $rp)
$pR = New-Object System.Drawing.Pen($colRed, 10.0)
$g.DrawPath($pR, $rp)
$rp.Dispose(); $pR.Dispose()

$fArR = New-Object System.Drawing.Font("Tahoma", 28, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fEnR = New-Object System.Drawing.Font("Segoe UI", 21, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

function Draw-ProhibitRing($g, [float]$cx, [float]$cy, [float]$r) {
    $p = New-Object System.Drawing.Pen($colRed, 16.0)
    $g.DrawEllipse($p, [float]($cx - $r), [float]($cy - $r), [float](2*$r), [float](2*$r))
    $d = $r * 0.707
    $g.DrawLine($p, [float]($cx - $d), [float]($cy - $d), [float]($cx + $d), [float]($cy + $d))
    $p.Dispose()
}

# Slot 1: No Smoking (cx = 176)
$g.FillRectangle($brDark, 124, 134, 86, 18)
$g.FillRectangle($brWhite, 192, 134, 6, 18)
$pSm = New-Object System.Drawing.Pen($colDark, 6.0)
$g.DrawArc($pSm, 200, 96, 22, 34, 210, 140)
$pSm.Dispose()
Draw-ProhibitRing $g 176 138 78
$arNoSm = ([char]0x0645)+([char]0x0645)+([char]0x0646)+([char]0x0648)+([char]0x0639)+" "+([char]0x0627)+([char]0x0644)+([char]0x062A)+([char]0x062F)+([char]0x062E)+([char]0x064A)+([char]0x0646)
$g.DrawString($arNoSm, $fArR, $brDark, [float]176.0, [float]264.0, $sfRTL)
$g.DrawString("NO SMOKING", $fEnR, $brRed, [float]176.0, [float]314.0, $sfC)

# Slot 2: No Food / Drink (cx = 512)
# Cup + burger silhouette
$g.FillRectangle($brDark, 468, 108, 34, 58)
$g.FillRectangle($brDark, 464, 102, 42, 8)
$g.FillEllipse($brDark, 514, 118, 46, 22)
$g.FillRectangle($brDark, 512, 142, 50, 16)
Draw-ProhibitRing $g 512 138 78
$arNoFd = ([char]0x0645)+([char]0x0645)+([char]0x0646)+([char]0x0648)+([char]0x0639)+" "+([char]0x0627)+([char]0x0644)+([char]0x0623)+([char]0x0643)+([char]0x0644)+" "+([char]0x0648)+([char]0x0627)+([char]0x0644)+([char]0x0634)+([char]0x0631)+([char]0x0628)
$g.DrawString($arNoFd, $fArR, $brDark, [float]512.0, [float]264.0, $sfRTL)
$g.DrawString("NO FOOD OR DRINK", $fEnR, $brRed, [float]512.0, [float]314.0, $sfC)

# Slot 3: Do Not Talk to Driver (cx = 848)
$g.FillEllipse($brDark, 804, 106, 36, 36)
$g.FillEllipse($brDark, 858, 106, 36, 36)
$pSp = New-Object System.Drawing.Pen($colDark, 6.0)
$g.DrawArc($pSp, 836, 112, 22, 26, -45, 90)
$pSp.Dispose()
Draw-ProhibitRing $g 848 138 78
$arNoTk = ([char]0x0645)+([char]0x0645)+([char]0x0646)+([char]0x0648)+([char]0x0639)+" "+([char]0x0627)+([char]0x0644)+([char]0x062A)+([char]0x062D)+([char]0x062F)+([char]0x062B)+" "+([char]0x0645)+([char]0x0639)+" "+([char]0x0627)+([char]0x0644)+([char]0x0633)+([char]0x0627)+([char]0x0626)+([char]0x0642)
$g.DrawString($arNoTk, $fArR, $brDark, [float]848.0, [float]264.0, $sfRTL)
$g.DrawString("DO NOT TALK TO DRIVER", $fEnR, $brRed, [float]848.0, [float]314.0, $sfC)

$fArR.Dispose(); $fEnR.Dispose()
$bmp.Save($OutRules, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

$brBlue.Dispose(); $brRed.Dispose(); $brGreen.Dispose(); $brWhite.Dispose(); $brDark.Dispose()
$sfC.Dispose(); $sfRTL.Dispose()
Write-Output "Generated all 8 M2.4 textures OK"
'''


def main():
    fd, ps1 = tempfile.mkstemp(suffix=".ps1")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(PS_SCRIPT)
        res = subprocess.run(
            [
                "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1,
                "-OutValidator", OUT_VALIDATOR,
                "-OutFrit", OUT_FRIT,
                "-OutWcBay", OUT_WC_BAY,
                "-OutWcFloor", OUT_WC_FLOOR,
                "-OutPriority", OUT_PRIORITY,
                "-OutEmgExit", OUT_EMG_EXIT,
                "-OutHammer", OUT_HAMMER,
                "-OutRules", OUT_RULES,
            ],
            capture_output=True, text=True, check=True,
        )
        print(res.stdout.strip())
        if res.stderr.strip():
            raise RuntimeError("PowerShell stderr:\n" + res.stderr.strip())
    finally:
        if os.path.exists(ps1):
            os.remove(ps1)

    for p in (OUT_VALIDATOR, OUT_FRIT, OUT_WC_BAY, OUT_WC_FLOOR, OUT_PRIORITY, OUT_EMG_EXIT, OUT_HAMMER, OUT_RULES):
        assert os.path.exists(p) and os.path.getsize(p) > 2000, f"Missing/empty texture: {p}"
        print(f"  {os.path.basename(p):30s} -> {os.path.getsize(p):7d} bytes")


if __name__ == "__main__":
    main()
