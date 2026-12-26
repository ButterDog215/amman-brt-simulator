Add-Type -AssemblyName System.Drawing

$outDir = "C:\BRT Project\assets\textures\branding"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function U($s) { return [System.Text.RegularExpressions.Regex]::Unescape($s) }

$AR_AMMAN    = U "\u0639\u0645\u0651\u0627\u0646"
$AR_ALBAS    = U "\u0627\u0644\u0628\u0627\u0635"
$AR_SARE3    = U "\u0633\u0631\u064a\u0639 \u0627\u0644\u062a\u0631\u062f\u062f"
$STR_GURSEL  = U "G\u00dcRSEL"

function New-Canvas([int]$w, [int]$h) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.Clear([System.Drawing.Color]::Transparent)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    return @($bmp, $g)
}

function Save-Canvas($bmp, $g, [string]$name) {
    $path = Join-Path $outDir $name
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
    Write-Host "Saved $name"
}

function Make-RTLFormat($align = [System.Drawing.StringAlignment]::Center) {
    $sf = New-Object System.Drawing.StringFormat
    $sf.FormatFlags = [System.Drawing.StringFormatFlags]::DirectionRightToLeft -bor [System.Drawing.StringFormatFlags]::NoWrap
    $sf.Alignment = $align
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    return $sf
}

function Make-LTRFormat($align = [System.Drawing.StringAlignment]::Center) {
    $sf = New-Object System.Drawing.StringFormat
    $sf.FormatFlags = [System.Drawing.StringFormatFlags]::NoWrap
    $sf.Alignment = $align
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    return $sf
}

$whiteBrush = [System.Drawing.Brushes]::White
$clearBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::Transparent)

# ==============================================================================
# FIX 1: decal_amman_brt_crest.png (1800 x 600 px — Exact 3.0 : 1 Aspect Ratio!)
#   Right: True 1:1 Square Amman Municipality Crest (520 x 520, x=1220..1740, y=40..560)
#   Left:  Heavy Bold Stacked RTL "الباص" (235 px) over "سريع التردد" (125 px)
# ==============================================================================
$bmp, $g = New-Canvas 1800 600

$sqX = 1220; $sqY = 40; $sqS = 520
$g.FillRectangle($whiteBrush, $sqX, $sqY, $sqS, $sqS)

$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
$hillPen1 = New-Object System.Drawing.Pen([System.Drawing.Color]::Transparent, 24)
$hillPen2 = New-Object System.Drawing.Pen([System.Drawing.Color]::Transparent, 18)

# Stepped orthogonal rectangular rooftop silhouettes along very top edge (y=40) — ZERO triangles!
foreach ($topBox in @(
    @(0, 42, 62), @(42, 34, 34), @(148, 52, 42), @(200, 32, 22),
    @(322, 58, 46), @(380, 32, 26), @(462, 58, 66)
)) {
    $g.FillRectangle($clearBrush, ($sqX + $topBox[0]), $sqY, $topBox[1], $topBox[2])
}

# 3 sweeping curved hill ribbon cutouts in upper 56% (y=40..330)
$g.DrawBezier($hillPen2, ($sqX - 10), ($sqY + 185), ($sqX + 100), ($sqY + 86),  ($sqX + 230), ($sqY + 94),  ($sqX + 345), ($sqY + 204))
$g.DrawBezier($hillPen2, ($sqX + 185), ($sqY + 195), ($sqX + 305), ($sqY + 80), ($sqX + 430), ($sqY + 92),  ($sqX + 532), ($sqY + 192))
# Bold foreground hill arch sweeping from (1235, 300) peaking at (1450, 225) down to (1725, 290)
$g.DrawBezier($hillPen1, ($sqX - 10), ($sqY + 272), ($sqX + 125), ($sqY + 150), ($sqX + 385), ($sqY + 152), ($sqX + 532), ($sqY + 265))

# Stepped cubic rectangular limestone houses along the foreground hill crest (14-22 px wide, strictly orthogonal!)
foreach ($hb in @(
    @(64, 120, 22, 18), @(92, 106, 18, 22), @(116, 114, 20, 16),
    @(186, 198, 22, 18), @(214, 186, 20, 22), @(240, 182, 22, 20), @(268, 190, 18, 18), @(292, 198, 20, 16),
    @(346, 112, 22, 18), @(374, 102, 18, 22), @(398, 118, 20, 16)
)) {
    $g.FillRectangle($clearBrush, ($sqX + $hb[0]), ($sqY + $hb[1]), $hb[2], $hb[3])
}

# Lower 44% (y=330..560): Heavy connected RTL "عمّان" (165 px) breaking cleanly into bottom crimson edge!
$fCrest = New-Object System.Drawing.Font("Segoe UI", 165, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString($AR_AMMAN, $fCrest, $clearBrush, (New-Object System.Drawing.RectangleF(1240, 336, 480, 240)), (Make-RTLFormat))

$hillPen1.Dispose(); $hillPen2.Dispose()
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceOver

# Left Side (x=40..1170): Heavy Bold Stacked RTL "الباص" (235 px) over "سريع التردد" (125 px)
$fTop = New-Object System.Drawing.Font("Segoe UI", 235, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fBot = New-Object System.Drawing.Font("Segoe UI", 125, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$sfRight = Make-RTLFormat ([System.Drawing.StringAlignment]::Near)
$g.DrawString($AR_ALBAS, $fTop, $whiteBrush, (New-Object System.Drawing.RectangleF(40, 42, 1125, 285)), $sfRight)
$g.DrawString($AR_SARE3, $fBot, $whiteBrush, (New-Object System.Drawing.RectangleF(40, 345, 1125, 195)), $sfRight)
Save-Canvas $bmp $g "decal_amman_brt_crest.png"

# ==============================================================================
# FIX 2: decal_gursel_autobus.png (1200 x 450 px — Exact 2.67 : 1 Staggered Lockup!)
#   Top Tier:    [Road-Wedge Circle] GÜRSEL  ───────────────
#   Bottom Tier: ───────────────  autobus
# ==============================================================================
$bmp, $g = New-Canvas 1200 450

# Top Tier (y = 35..205): Road-Wedge Circle (diameter 148 px at x=20..168, cy=120)
$diam = 148.0; $r = 74.0; $cx = 96.0; $cy = 122.0
$g.FillEllipse($whiteBrush, ($cx - $r), ($cy - $r), $diam, $diam)
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
$wedge = [System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF(($cx - $r * 0.92), ($cy + $r * 0.52))),
    (New-Object System.Drawing.PointF(($cx - $r * 0.36), ($cy + $r * 0.98))),
    (New-Object System.Drawing.PointF(($cx + $r * 0.78), ($cy - $r * 0.44))),
    (New-Object System.Drawing.PointF(($cx + $r * 0.62), ($cy - $r * 0.62)))
)
$g.FillPolygon($clearBrush, $wedge)
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceOver

# Bold 10-deg forward slanted uppercase GÜRSEL (122 px) at x=200..700
$oldTx = $g.Transform
$mat = New-Object System.Drawing.Drawing2D.Matrix
$mat.Translate(200.0, 126.0)
$mat.Shear(-0.176, 0.0)
$g.Transform = $mat
$fGur = New-Object System.Drawing.Font("Arial", 118, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString($STR_GURSEL, $fGur, $whiteBrush, (New-Object System.Drawing.RectangleF(0.0, -76.0, 560.0, 152.0)), (Make-LTRFormat ([System.Drawing.StringAlignment]::Near)))
$g.Transform = $oldTx

# Top-Right Accent Rule (x=730..1170, y=135..147, 12 px thick)
$g.FillRectangle($whiteBrush, 730, 135, 440, 12)

# Bottom Tier (y = 240..410):
# Bottom-Left Accent Rule (x=30..530, y=335..347, 12 px thick)
$g.FillRectangle($whiteBrush, 30, 335, 500, 12)
# Bottom-Right: Bold clean rounded lowercase "autobus" (132 px, upright, tightly tracked)
$fAut = New-Object System.Drawing.Font("Segoe UI", 132, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString("autobus", $fAut, $whiteBrush, (New-Object System.Drawing.RectangleF(555, 232, 625, 185)), (Make-LTRFormat ([System.Drawing.StringAlignment]::Near)))
Save-Canvas $bmp $g "decal_gursel_autobus.png"

# ==============================================================================
# FIX 3: Continuous, Crisp Vector-Traced Amman Skyline (4096 x 1024 px)
#   Mapped linearly to Y = +1.05 .. +5.76 m (span 4.71 m), Z = 0.30 .. 1.54 m (span 1.24 m)
# ==============================================================================
function Build-TracedAmmanSkyline([string]$fileName, [bool]$isCurb) {
    $W = 4096; $H = 1024
    $yMin = 1.05; $yMax = 5.76
    $zMin = 0.30; $zMax = 1.54
    $bmp, $g = New-Canvas $W $H

    function ZSkirtSafe([float]$y) {
        if ($y -le 3.23) { return 0.320 }
        return 0.320 + (($y - 3.23) / (5.99 - 3.23)) * 0.105
    }

    function ToPx([float]$y, [float]$z) {
        $u = ($y - $yMin) / ($yMax - $yMin)
        if ($isCurb) { $u = 1.0 - $u }
        $v = ($zMax - $z) / ($zMax - $zMin)
        return @(($u * $W), ($v * $H))
    }

    function FillWorldPoly($ptsYZ) {
        $arr = New-Object System.Collections.Generic.List[System.Drawing.PointF]
        foreach ($pt in $ptsYZ) {
            $p = ToPx $pt[0] $pt[1]
            $arr.Add((New-Object System.Drawing.PointF($p[0], $p[1])))
        }
        $g.FillPolygon($whiteBrush, $arr.ToArray())
    }

    function FillWorldRect([float]$ya, [float]$yb, [float]$za, [float]$zb) {
        FillWorldPoly @(@($ya, $za), @($yb, $za), @($yb, $zb), @($ya, $zb))
    }

    function DrawWorldBeam([float]$y1, [float]$z1, [float]$y2, [float]$z2, [float]$thickM) {
        $dy = $y2 - $y1; $dz = $z2 - $z1
        $len = [Math]::Sqrt($dy*$dy + $dz*$dz)
        if ($len -lt 0.0001) { return }
        $ny = -$dz / $len * ($thickM * 0.5)
        $nz =  $dy / $len * ($thickM * 0.5)
        FillWorldPoly @(
            @(($y1 + $ny), ($z1 + $nz)),
            @(($y2 + $ny), ($z2 + $nz)),
            @(($y2 - $ny), ($z2 - $nz)),
            @(($y1 - $ny), ($z1 - $nz))
        )
    }

    # 1. Continuous Lower Connecting Ribbon & BRT Pavilion (Y = 1.05 .. 1.76 m)
    FillWorldPoly @(@(1.05, 0.412), @(1.28, 0.412), @(1.76, 0.420), @(1.76, 0.460), @(1.28, 0.438), @(1.05, 0.438))
    # BRT Pavilion pitched trapezoid canopy roof
    FillWorldPoly @(@(1.22, 0.59), @(1.49, 0.67), @(1.74, 0.59), @(1.70, 0.56), @(1.26, 0.56))
    # 3 crisp vertical white pillars (0.035 m wide at Y = 1.31, 1.46, 1.62)
    foreach ($py in @(1.31, 1.46, 1.62)) {
        FillWorldRect ($py - 0.0175) ($py + 0.0175) 0.425 0.575
    }

    # 2. King Abdullah Mosque Dome + Twin Spires (Y = 1.64 .. 2.28 m)
    # Solid continuous white mosque body sloping cleanly down to Z=0.34 beside front of rear arch!
    FillWorldPoly @(@(1.64, 0.42), @(2.08, 0.34), @(2.26, 0.34), @(2.26, 0.64), @(1.70, 0.64), @(1.64, 0.48))
    # Broad smooth hemispherical mosque dome (center 1.91, 0.62, rx=0.21, rz=0.26 -> peaks at Z=0.88)
    $mDome = @()
    for ($k = 0; $k -le 32; $k++) {
        $ang = [Math]::PI * ($k / 32.0)
        $mDome += ,@( (1.91 - 0.21 * [Math]::Cos($ang)), (0.62 + 0.26 * [Math]::Sin($ang)) )
    }
    FillWorldPoly $mDome
    # Tiny 0.03 m finial needle
    FillWorldPoly @(@(1.902, 0.87), @(1.918, 0.87), @(1.910, 0.915))
    # Secondary pointed dome/spire (Y = 2.09..2.16, peaking at Z = 0.98)
    FillWorldPoly @(@(2.06, 0.58), @(2.17, 0.58), @(2.155, 0.86), @(2.125, 0.98), @(2.09, 0.86))
    # Tall capped minaret spire (Y = 2.18..2.24 rising to Z = 1.15, balcony cap 2.155..2.265, finial 1.17)
    FillWorldRect 2.180 2.240 0.34 1.15
    FillWorldRect 2.155 2.265 1.09 1.14
    FillWorldPoly @(@(2.19, 1.14), @(2.23, 1.14), @(2.21, 1.175))

    # 3. Abdoun Cable-Stayed Bridge + Leaning Y-Pylon + Central Amphitheater Dome (Y = 2.68 .. 4.35 m)
    # Upper bridge mast tip above rear wheel arch
    FillWorldPoly @(@(2.72, 1.02), @(2.82, 1.10), @(2.88, 1.06), @(2.80, 0.96))
    # Crisp straight white stay-cable fan (0.016 m thick strokes)
    DrawWorldBeam 2.82 1.07 3.48 0.60 0.016
    DrawWorldBeam 2.82 1.07 3.36 0.56 0.016
    DrawWorldBeam 2.82 1.07 3.24 0.54 0.016
    DrawWorldBeam 3.16 0.56 3.54 1.16 0.016
    DrawWorldBeam 3.28 0.66 3.54 1.16 0.016
    DrawWorldBeam 3.40 0.78 3.54 1.16 0.016
    DrawWorldBeam 3.64 1.12 4.38 0.88 0.016
    DrawWorldBeam 3.64 1.12 4.38 0.96 0.016
    DrawWorldBeam 3.64 1.12 4.38 1.04 0.016

    # Thick leaning Y-pylon arms dipping all the way down to Z_skirt_safe + 0.015!
    DrawWorldBeam 3.50 1.16 3.86 0.35 0.100
    DrawWorldBeam 4.36 1.14 4.08 0.36 0.090

    # Solid continuous white central amphitheater/dome mass fused solidly between Y-pylon arms
    $cDome = @(@(3.74, 0.46), @(4.26, 0.48))
    for ($k = 0; $k -le 24; $k++) {
        $ang = [Math]::PI * ($k / 24.0)
        $cDome += ,@( (4.00 + 0.26 * [Math]::Cos($ang)), (0.72 + 0.33 * [Math]::Pow([Math]::Sin($ang), 0.75)) )
    }
    FillWorldPoly $cDome

    # Continuous sweeping white bottom deck line keeping crisp 0.09-0.11 m crimson skirt margin!
    FillWorldPoly @(@(3.22, 0.43), @(3.75, 0.45), @(4.40, 0.48), @(5.68, 0.52), @(5.68, 0.58), @(4.40, 0.54), @(3.75, 0.51), @(3.22, 0.49))

    # 4. Citadel Twin Pillars + Slender Tower + Curved Abdali Skyscraper + Sharp Rear Tail (Y = 4.35 .. 5.74 m)
    # Solid continuous white cityscape base across louver zone (Z = 0.49..1.06, rising smoothly along skirt margin)
    FillWorldPoly @(@(4.35, 0.485), @(5.58, 0.525), @(5.58, 1.06), @(4.35, 1.06))

    # Twin Citadel / Temple of Hercules Columns (4.47..4.58 & 4.74..4.85) + Tilted Stone Lintel
    FillWorldRect 4.47 4.58 0.94 1.44
    FillWorldRect 4.74 4.85 0.94 1.48
    FillWorldPoly @(@(4.44, 1.42), @(4.88, 1.49), @(4.88, 1.41), @(4.44, 1.35))

    # Slender Mid-Rear Tower (Y = 4.95..5.09, Z = 1.32 w/ smooth rounded top)
    FillWorldRect 4.95 5.09 0.90 1.26
    $slCap = @()
    for ($k = 0; $k -le 10; $k++) {
        $ang = [Math]::PI * ($k / 10.0)
        $slCap += ,@( (5.02 - 0.07 * [Math]::Cos($ang)), (1.26 + 0.062 * [Math]::Sin($ang)) )
    }
    FillWorldPoly $slCap

    # Curved Abdali Sail Skyscraper (Y = 5.17..5.54, straight vertical front Z=0.52..1.44, smooth convex quarter-ellipse crown!)
    $sail = @(@(5.17, 0.52), @(5.54, 0.53), @(5.54, 1.15))
    for ($k = 0; $k -le 18; $k++) {
        $ang = ([Math]::PI * 0.5) * ($k / 18.0)  # 0 at (5.54, 1.15) -> pi/2 at (5.17, 1.44)
        $yy = 5.17 + 0.37 * [Math]::Cos($ang)
        $zz = 1.15 + 0.29 * [Math]::Sin($ang)
        $sail += ,@($yy, $zz)
    }
    FillWorldPoly $sail

    # Sleek Diagonal Rear Tail Fin (Y = 5.54..5.74, Z = 0.53..0.80)
    FillWorldPoly @(@(5.54, 0.53), @(5.74, 0.80), @(5.54, 0.80))

    # ==========================================================================
    # 5. Clean Alpha = 0 Cutouts (Applied LAST via SourceCopy!)
    # ==========================================================================
    $g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy

    function ClearWorldRect([float]$ya, [float]$yb, [float]$za, [float]$zb) {
        $pa = ToPx $ya $zb; $pb = ToPx $yb $za
        $rx = [Math]::Min($pa[0], $pb[0]); $rw = [Math]::Abs($pb[0] - $pa[0])
        $ry = [Math]::Min($pa[1], $pb[1]); $rh = [Math]::Abs($pb[1] - $pa[1])
        $g.FillRectangle($clearBrush, $rx, $ry, $rw, $rh)
    }

    # Crisp crimson vertical slots between Citadel columns, slender tower & Abdali tower
    ClearWorldRect 4.58 4.74 0.94 1.38
    ClearWorldRect 4.85 4.95 1.06 1.48
    ClearWorldRect 5.09 5.17 1.06 1.48
    # Small clean crimson trapezoid cutout between the two lower Y-pylon legs (Y=3.90..4.04, Z=0.35..0.46)
    ClearWorldRect 3.90 4.04 0.33 0.455

    # Circular rear wheel arch cutout (Y=2.68, Z=0.48, R=0.56 m) + vertical drop below Z=0.48
    $archCut = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    $p0 = ToPx (2.68 - 0.56) 0.28; $archCut.Add((New-Object System.Drawing.PointF($p0[0], $p0[1])))
    for ($k = 0; $k -le 32; $k++) {
        $ang = [Math]::PI - [Math]::PI * ($k / 32.0)
        $pt = ToPx (2.68 + 0.56 * [Math]::Cos($ang)) (0.48 + 0.56 * [Math]::Sin($ang))
        $archCut.Add((New-Object System.Drawing.PointF($pt[0], $pt[1])))
    }
    $p1 = ToPx (2.68 + 0.56) 0.28; $archCut.Add((New-Object System.Drawing.PointF($p1[0], $p1[1])))
    $g.FillPolygon($clearBrush, $archCut.ToArray())

    # Amber side clearance markers, Curb fuel hatch & exact dark horizontal engine louver slots
    if ($isCurb) {
        ClearWorldRect 3.56 3.68 0.42 0.48
        ClearWorldRect 5.09 5.21 0.46 0.52
        ClearWorldRect 3.81 3.835 0.555 0.945
        ClearWorldRect 4.245 4.27 0.555 0.945
        ClearWorldRect 3.81 4.27 0.555 0.575
        ClearWorldRect 3.81 4.27 0.925 0.945
        ClearWorldRect 3.84 3.91 0.73 0.77
        $pitch = (1.14 - 0.50) / 16.0
        foreach ($yc in @(4.60, 4.96)) {
            for ($k = 0; $k -lt 16; $k++) {
                $zs = 0.50 + ($k + 0.5) * $pitch
                ClearWorldRect ($yc - 0.15) ($yc + 0.15) ($zs - $pitch * 0.28) ($zs + $pitch * 0.28)
            }
        }
    } else {
        ClearWorldRect 4.04 4.16 0.45 0.51
        $pitch = (1.12 - 0.50) / 15.0
        foreach ($yc in @(4.825, 5.175)) {
            for ($k = 0; $k -lt 15; $k++) {
                $zs = 0.50 + ($k + 0.5) * $pitch
                ClearWorldRect ($yc - 0.15) ($yc + 0.15) ($zs - $pitch * 0.28) ($zs + $pitch * 0.28)
            }
        }
    }

    # Strict alpha=0 clip below Z_skirt_safe(y) and past Y = +5.75 m
    $zsMin = ZSkirtSafe $yMin; $zsMid = ZSkirtSafe 3.23; $zsMax = ZSkirtSafe $yMax
    $slopeCut = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    foreach ($pt in @(
        @(($yMin - 0.1), ($zMin - 0.1)), @(($yMax + 0.1), ($zMin - 0.1)),
        @(($yMax + 0.1), $zsMax), @(3.23, $zsMid), @(($yMin - 0.1), $zsMin)
    )) {
        $p = ToPx $pt[0] $pt[1]
        $slopeCut.Add((New-Object System.Drawing.PointF($p[0], $p[1])))
    }
    $g.FillPolygon($clearBrush, $slopeCut.ToArray())
    ClearWorldRect 5.75 ($yMax + 0.2) ($zMin - 0.1) ($zMax + 0.1)

    Save-Canvas $bmp $g $fileName
}

Build-TracedAmmanSkyline "decal_skyline_driver.png" $false
Build-TracedAmmanSkyline "decal_skyline_curb.png"   $true

Write-Host "ALL PASS 8d BRANDING PNG TEXTURES GENERATED!"
