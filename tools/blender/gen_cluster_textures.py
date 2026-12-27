"""Generate ultra-crisp 2048x1024 Cold-and-Dark King Long instrument cluster dial artwork (M2.3j).

Outputs:
  C:\BRT Project\assets\textures\cockpit\cockpit_cluster_dials.png

Layout (372 x 186 mm -> 2048 x 1024 px, exact 1:1 square pixels, Emission = 0.0):
  - Left Large Dial:  Tachometer 0..35 (x100 r/min), center (-116, +22) mm, R=44 mm, 220 deg CW (+200 -> -20)
  - Right Large Dial: Speedometer 0..140 (km/h),     center (+116, +22) mm, R=44 mm, 220 deg CW (+200 -> -20)
  - Center LCD Cutout: 124 x 78 mm blank dark recess, center (0, +19) mm
  - 4 Bottom Mini-Gauges (R=20 mm, v=-48 mm, 120 deg CW from +150 -> +30):
      1. (-140, -48) Battery Voltage (18, 24, 32 V)
      2. (-90,  -48) Air Brake Pressure (0, 5, 10, 12 bar; red 0..6)
      3. (+90,  -48) Engine Coolant Temp (40, 80, 120 C; red 100..120)
      4. (+140, -48) Fuel Level (0, 1/2, 1/1; red 0..1/8)
"""

import os
import subprocess
import tempfile

TEX_DIR = r"C:\BRT Project\assets\textures\cockpit"
OUT_PNG = os.path.join(TEX_DIR, "cockpit_cluster_dials.png")

PS_SCRIPT = r'''
param([string]$OutPath)
Add-Type -AssemblyName System.Drawing

$W = 2048
$H = 1024
$plateW = 0.372
$plateH = 0.186
$pxPerM = $W / $plateW

function ToX([double]$u) { return [float](($u / $plateW + 0.5) * $W) }
function ToY([double]$v) { return [float]((0.5 - $v / $plateH) * $H) }
function ToR([double]$r) { return [float]($r * $pxPerM) }

$bmp = New-Object System.Drawing.Bitmap($W, $H, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality

# Matte charcoal anti-glare faceplate (#17191D) with subtle horizontal brushed sheen
$bgRect = New-Object System.Drawing.Rectangle(0, 0, $W, $H)
$bgBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Point(0, 0)),
    (New-Object System.Drawing.Point(0, $H)),
    [System.Drawing.Color]::FromArgb(255, 25, 28, 33),
    [System.Drawing.Color]::FromArgb(255, 19, 21, 25)
)
$g.FillRectangle($bgBrush, $bgRect)
$bgBrush.Dispose()

# Very subtle micro-brushed horizontal texture
$rng = New-Object System.Random(2026)
for ($y = 0; $y -lt $H; $y += 2) {
    $a = $rng.Next(2, 7)
    $c = if ($rng.Next(2) -eq 0) { [System.Drawing.Color]::FromArgb($a, 255, 255, 255) } else { [System.Drawing.Color]::FromArgb($a, 0, 0, 0) }
    $p = New-Object System.Drawing.Pen($c, 1.0)
    $g.DrawLine($p, 0, $y, $W, $y)
    $p.Dispose()
}

# Center LCD dark recess backdrop (blank, unlit)
$lcdX = ToX(-0.064)
$lcdY = ToY(0.060)
$lcdW = ToR(0.128)
$lcdH = ToR(0.082)
$lcdBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 10, 12, 15))
$g.FillRectangle($lcdBrush, $lcdX, $lcdY, $lcdW, $lcdH)
$lcdBrush.Dispose()

# Common colors (Cold & Dark, crisp daylight white + unlit crimson #A82222)
$colWhite   = [System.Drawing.Color]::FromArgb(255, 236, 239, 244)
$colSoftW   = [System.Drawing.Color]::FromArgb(255, 196, 202, 212)
$colCrimson = [System.Drawing.Color]::FromArgb(255, 168, 34, 34)
$colDialBg  = [System.Drawing.Color]::FromArgb(255, 17, 19, 23)
$colRingSub = [System.Drawing.Color]::FromArgb(255, 42, 46, 54)

$brWhite   = New-Object System.Drawing.SolidBrush($colWhite)
$brSoftW   = New-Object System.Drawing.SolidBrush($colSoftW)
$brCrimson = New-Object System.Drawing.SolidBrush($colCrimson)
$brDialBg  = New-Object System.Drawing.SolidBrush($colDialBg)

$sf = New-Object System.Drawing.StringFormat
$sf.Alignment = [System.Drawing.StringAlignment]::Center
$sf.LineAlignment = [System.Drawing.StringAlignment]::Center

function Draw-DialBase([double]$cu, [double]$cv, [double]$rm) {
    $cx = ToX($cu); $cy = ToY($cv); $r = ToR($rm)
    $g.FillEllipse($brDialBg, $cx - $r, $cy - $r, 2*$r, 2*$r)
    $penRing = New-Object System.Drawing.Pen($colRingSub, 2.5)
    $g.DrawEllipse($penRing, $cx - $r + 2, $cy - $r + 2, 2*$r - 4, 2*$r - 4)
    $penRing.Dispose()
}

function Draw-ArcBand([double]$cu, [double]$cv, [double]$rBand, [double]$degStartMath, [double]$degEndMath, [float]$widthPx, $color) {
    # Convert math angle (0=3:00, +90=12:00 CCW) to GDI+ clockwise angle (0=3:00, +90=6:00)
    $cx = ToX($cu); $cy = ToY($cv); $r = ToR($rBand)
    $gdiStart = (360.0 - $degStartMath) % 360.0
    if ($gdiStart -lt 0) { $gdiStart += 360.0 }
    $sweepCW = $degStartMath - $degEndMath
    $pen = New-Object System.Drawing.Pen($color, $widthPx)
    $pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Flat
    $pen.EndCap   = [System.Drawing.Drawing2D.LineCap]::Flat
    $g.DrawArc($pen, $cx - $r, $cy - $r, 2*$r, 2*$r, [float]$gdiStart, [float]$sweepCW)
    $pen.Dispose()
}

function Draw-Tick([double]$cu, [double]$cv, [double]$rIn, [double]$rOut, [double]$degMath, [float]$wPx, $color) {
    $rad = $degMath * [Math]::PI / 180.0
    $cx = ToX($cu); $cy = ToY($cv)
    $ri = ToR($rIn); $ro = ToR($rOut)
    $x1 = [float]($cx + [Math]::Cos($rad) * $ri)
    $y1 = [float]($cy - [Math]::Sin($rad) * $ri)
    $x2 = [float]($cx + [Math]::Cos($rad) * $ro)
    $y2 = [float]($cy - [Math]::Sin($rad) * $ro)
    $pen = New-Object System.Drawing.Pen($color, $wPx)
    $g.DrawLine($pen, $x1, $y1, $x2, $y2)
    $pen.Dispose()
}

function Draw-LabelPolar([double]$cu, [double]$cv, [double]$rLbl, [double]$degMath, [string]$txt, $font, $brush) {
    $rad = $degMath * [Math]::PI / 180.0
    $cx = ToX($cu); $cy = ToY($cv); $rl = ToR($rLbl)
    $x = [float]($cx + [Math]::Cos($rad) * $rl)
    $y = [float]($cy - [Math]::Sin($rad) * $rl)
    $g.DrawString($txt, $font, $brush, $x, $y, $sf)
}

# ==============================================================================
# 1. LEFT LARGE DIAL — TACHOMETER (0 .. 35, x100 r/min)
# ==============================================================================
$tU = -0.116; $tV = 0.022; $tR = 0.044
Draw-DialBase $tU $tV $tR

# Subtle outer guide arc (0..25 soft gray, 25..35 unlit crimson band)
Draw-ArcBand $tU $tV 0.0392 200.0 (200.0 - 220.0*(25.0/35.0)) 3.5 $colRingSub
Draw-ArcBand $tU $tV 0.0380 (200.0 - 220.0*(25.0/35.0)) -20.0 13.0 $colCrimson

$fontLargeNum = New-Object System.Drawing.Font("Segoe UI", 22, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fontUnit     = New-Object System.Drawing.Font("Segoe UI", 16, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)

for ($val = 0; $val -le 35; $val++) {
    $frac = $val / 35.0
    $ang = 200.0 - 220.0 * $frac
    $isRed = ($val -ge 25)
    $cTick = if ($isRed) { $colCrimson } else { $colWhite }
    if ($val % 5 -eq 0) {
        Draw-Tick $tU $tV 0.0345 0.0410 $ang 4.2 $cTick
        $brL = if ($isRed) { $brCrimson } else { $brWhite }
        Draw-LabelPolar $tU $tV 0.0272 $ang "$val" $fontLargeNum $brL
    } else {
        Draw-Tick $tU $tV 0.0372 0.0408 $ang 2.0 $cTick
    }
}
$g.DrawString([char]0x00D7 + "100 r/min", $fontUnit, $brSoftW, (ToX($tU)), (ToY($tV - 0.0245)), $sf)

# ==============================================================================
# 2. RIGHT LARGE DIAL — SPEEDOMETER (0 .. 140 km/h)
# ==============================================================================
$sU = 0.116; $sV = 0.022; $sR = 0.044
Draw-DialBase $sU $sV $sR
Draw-ArcBand $sU $sV 0.0392 200.0 -20.0 3.5 $colRingSub

for ($val = 0; $val -le 140; $val += 5) {
    $frac = $val / 140.0
    $ang = 200.0 - 220.0 * $frac
    if ($val % 20 -eq 0) {
        Draw-Tick $sU $sV 0.0345 0.0410 $ang 4.2 $colWhite
        Draw-LabelPolar $sU $sV 0.0268 $ang "$val" $fontLargeNum $brWhite
    } elseif ($val % 10 -eq 0) {
        Draw-Tick $sU $sV 0.0365 0.0410 $ang 2.6 $colSoftW
    } else {
        Draw-Tick $sU $sV 0.0382 0.0408 $ang 1.6 $colSoftW
    }
}
$g.DrawString("km/h", $fontUnit, $brSoftW, (ToX($sU)), (ToY($sV - 0.0245)), $sf)

# ==============================================================================
# 3. FOUR BOTTOM MINI-GAUGES (R = 20 mm, v = -48 mm, 120 deg CW: +150 -> +30)
# ==============================================================================
$fontMiniNum  = New-Object System.Drawing.Font("Segoe UI", 13.5, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fontMiniUnit = New-Object System.Drawing.Font("Segoe UI", 11.5, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$mV = -0.048; $mR = 0.020

# --- MINI 1: Far-Left Battery Voltage (18, 24, 32 V) ---
$u1 = -0.140
Draw-DialBase $u1 $mV $mR
Draw-ArcBand $u1 $mV 0.0172 150.0 30.0 2.5 $colRingSub
Draw-ArcBand $u1 $mV 0.0168 150.0 (150.0 - 120.0*(3.0/14.0)) 6.5 $colCrimson
Draw-ArcBand $u1 $mV 0.0168 (150.0 - 120.0*(12.0/14.0)) 30.0 6.5 $colCrimson
foreach ($v in @(18,20,22,24,26,28,30,32)) {
    $ang = 150.0 - 120.0*(($v - 18.0)/14.0)
    $isRed = ($v -le 20 -or $v -ge 30)
    $ct = if ($isRed) { $colCrimson } else { $colWhite }
    if ($v -eq 18 -or $v -eq 24 -or $v -eq 32) {
        Draw-Tick $u1 $mV 0.0145 0.0185 $ang 2.8 $ct
        Draw-LabelPolar $u1 $mV 0.0108 $ang "$v" $fontMiniNum $brWhite
    } else {
        Draw-Tick $u1 $mV 0.0158 0.0183 $ang 1.6 $ct
    }
}
# Battery icon [- +] at 6:00 below spindle
$bx = ToX($u1); $by = ToY($mV - 0.0095)
$penIcon = New-Object System.Drawing.Pen($colWhite, 2.0)
$g.DrawRectangle($penIcon, [float]($bx - 13), [float]($by - 7), 26.0, 15.0)
$g.FillRectangle($brWhite, [float]($bx - 10), [float]($by - 10), 5.0, 3.0)
$g.FillRectangle($brWhite, [float]($bx + 5),  [float]($by - 10), 5.0, 3.0)
$g.DrawLine($penIcon, [float]($bx - 9), [float]$by, [float]($bx - 3), [float]$by)
$g.DrawLine($penIcon, [float]($bx + 3), [float]$by, [float]($bx + 9), [float]$by)
$g.DrawLine($penIcon, [float]($bx + 6), [float]($by - 3), [float]($bx + 6), [float]($by + 3))
$g.DrawString("V", $fontMiniUnit, $brSoftW, $bx, (ToY($mV - 0.0152)), $sf)

# --- MINI 2: Inner-Left Air Brake Pressure (0, 5, 10, 12 bar; red 0..6) ---
$u2 = -0.090
Draw-DialBase $u2 $mV $mR
Draw-ArcBand $u2 $mV 0.0172 150.0 30.0 2.5 $colRingSub
Draw-ArcBand $u2 $mV 0.0168 150.0 90.0 6.5 $colCrimson
for ($v = 0; $v -le 12; $v++) {
    $ang = 150.0 - 120.0*($v/12.0)
    $ct = if ($v -le 6) { $colCrimson } else { $colWhite }
    if ($v -eq 0 -or $v -eq 5 -or $v -eq 10 -or $v -eq 12) {
        Draw-Tick $u2 $mV 0.0145 0.0185 $ang 2.8 $ct
        Draw-LabelPolar $u2 $mV 0.0108 $ang "$v" $fontMiniNum $brWhite
    } elseif ($v % 2 -eq 0) {
        Draw-Tick $u2 $mV 0.0158 0.0183 $ang 1.6 $ct
    }
}
# Air brake pressure icon (circle w/ brake shoes + air wave)
$ax = ToX($u2); $ay = ToY($mV - 0.0092)
$g.DrawEllipse($penIcon, [float]($ax - 7), [float]($ay - 7), 14.0, 14.0)
$g.DrawArc($penIcon, [float]($ax - 11), [float]($ay - 11), 22.0, 22.0, 140.0, 80.0)
$g.DrawArc($penIcon, [float]($ax - 11), [float]($ay - 11), 22.0, 22.0, -40.0, 80.0)
$g.DrawString("bar", $fontMiniUnit, $brSoftW, $ax, (ToY($mV - 0.0152)), $sf)

# --- MINI 3: Inner-Right Engine Coolant Temperature (40, 80, 120 C; red 100..120) ---
$u3 = 0.090
Draw-DialBase $u3 $mV $mR
Draw-ArcBand $u3 $mV 0.0172 150.0 30.0 2.5 $colRingSub
Draw-ArcBand $u3 $mV 0.0168 60.0 30.0 6.5 $colCrimson
for ($v = 40; $v -le 120; $v += 10) {
    $ang = 150.0 - 120.0*(($v - 40.0)/80.0)
    $ct = if ($v -ge 100) { $colCrimson } else { $colWhite }
    if ($v -eq 40 -or $v -eq 80 -or $v -eq 120) {
        Draw-Tick $u3 $mV 0.0145 0.0185 $ang 2.8 $ct
        Draw-LabelPolar $u3 $mV 0.0108 $ang "$v" $fontMiniNum $brWhite
    } else {
        Draw-Tick $u3 $mV 0.0158 0.0183 $ang 1.6 $ct
    }
}
# Coolant thermometer-in-waves icon
$cx3 = ToX($u3); $cy3 = ToY($mV - 0.0092)
$g.DrawLine($penIcon, [float]$cx3, [float]($cy3 - 9), [float]$cx3, [float]($cy3 + 4))
$g.FillEllipse($brWhite, [float]($cx3 - 3.5), [float]($cy3 + 2), 7.0, 7.0)
$g.DrawLine($penIcon, [float]$cx3, [float]($cy3 - 6), [float]($cx3 + 5), [float]($cy3 - 6))
$g.DrawLine($penIcon, [float]$cx3, [float]($cy3 - 2), [float]($cx3 + 5), [float]($cy3 - 2))
$g.DrawLine($penIcon, [float]($cx3 - 11), [float]($cy3 + 9), [float]($cx3 - 4), [float]($cy3 + 7))
$g.DrawLine($penIcon, [float]($cx3 + 4),  [float]($cy3 + 7), [float]($cx3 + 11), [float]($cy3 + 9))
$g.DrawString([char]0x00B0 + "C", $fontMiniUnit, $brSoftW, $cx3, (ToY($mV - 0.0154)), $sf)

# --- MINI 4: Far-Right Fuel Level (0, 1/2, 1/1; red 0..1/8) ---
$u4 = 0.140
Draw-DialBase $u4 $mV $mR
Draw-ArcBand $u4 $mV 0.0172 150.0 30.0 2.5 $colRingSub
Draw-ArcBand $u4 $mV 0.0168 150.0 135.0 6.5 $colCrimson
for ($i = 0; $i -le 8; $i++) {
    $frac = $i / 8.0
    $ang = 150.0 - 120.0 * $frac
    $ct = if ($i -le 1) { $colCrimson } else { $colWhite }
    if ($i -eq 0 -or $i -eq 4 -or $i -eq 8) {
        Draw-Tick $u4 $mV 0.0145 0.0185 $ang 2.8 $ct
        $lbl = if ($i -eq 0) { "0" } elseif ($i -eq 4) { "1/2" } else { "1/1" }
        Draw-LabelPolar $u4 $mV 0.0108 $ang $lbl $fontMiniNum $brWhite
    } else {
        Draw-Tick $u4 $mV 0.0158 0.0183 $ang 1.6 $ct
    }
}
# Fuel pump icon
$fx = ToX($u4); $fy = ToY($mV - 0.0095)
$g.DrawRectangle($penIcon, [float]($fx - 7), [float]($fy - 8), 11.0, 16.0)
$g.FillRectangle($brWhite, [float]($fx - 5), [float]($fy - 6), 7.0, 5.0)
$g.DrawLine($penIcon, [float]($fx + 4), [float]($fy - 3), [float]($fx + 9), [float]($fy + 1))
$g.DrawLine($penIcon, [float]($fx + 9), [float]($fy + 1), [float]($fx + 9), [float]($fy + 7))
$g.DrawLine($penIcon, [float]($fx - 9), [float]($fy + 8), [float]($fx + 6), [float]($fy + 8))

$penIcon.Dispose()
$fontLargeNum.Dispose()
$fontUnit.Dispose()
$fontMiniNum.Dispose()
$fontMiniUnit.Dispose()
$brWhite.Dispose()
$brSoftW.Dispose()
$brCrimson.Dispose()
$brDialBg.Dispose()
$sf.Dispose()
$g.Dispose()

$dir = [System.IO.Path]::GetDirectoryName($OutPath)
if (!(Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
$bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
Write-Output "Saved: $OutPath ($W x $H)"
'''


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    fd, ps1_path = tempfile.mkstemp(suffix=".ps1")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(PS_SCRIPT)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1_path, "-OutPath", OUT_PNG],
            capture_output=True, text=True, check=True,
        )
        print(res.stdout.strip())
        if res.stderr.strip():
            print("PS stderr:", res.stderr.strip())
    finally:
        if os.path.exists(ps1_path):
            os.remove(ps1_path)
    assert os.path.exists(OUT_PNG) and os.path.getsize(OUT_PNG) > 10000, "Failed to generate cluster PNG"
    print(f"gen_cluster_textures OK -> {OUT_PNG} ({os.path.getsize(OUT_PNG)} bytes)")


if __name__ == "__main__":
    main()
