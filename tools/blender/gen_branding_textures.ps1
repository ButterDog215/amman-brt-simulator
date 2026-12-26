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
# FIX 2: decal_amman_brt_crest.png (1800 x 600 px — Official Amman Municipality Crest)
#   Left:  Extra-heavy bold "الباص" (260 px) over "سريع التردد" (140 px)
#   Right: True 1:1 520x520 square with curved valleys, cubic houses & edge-breaking "عمّان"
# ==============================================================================
$bmp, $g = New-Canvas 1800 600

$sqX = 1220; $sqY = 40; $sqS = 520
$g.FillRectangle($whiteBrush, $sqX, $sqY, $sqS, $sqS)

$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
$hillPenBold = New-Object System.Drawing.Pen([System.Drawing.Color]::Transparent, 28)
$hillPenMed  = New-Object System.Drawing.Pen([System.Drawing.Color]::Transparent, 22)

# Top Skyline Edge (y=40..95): stepped flat-roofed cubic building sky notches
foreach ($topBox in @(
    @(0, 44, 52), @(44, 30, 28), @(138, 48, 38), @(186, 28, 20),
    @(312, 54, 44), @(366, 28, 22), @(456, 64, 56)
)) {
    $g.FillRectangle($clearBrush, ($sqX + $topBox[0]), $sqY, $topBox[1], $topBox[2])
}

# Upper-Left Curved Valley Cutout (x=1245..1545, y=105..205) + 4 flat-roofed notches
$g.DrawBezier($hillPenMed, 1245, 168, 1340, 122, 1445, 136, 1538, 196)
foreach ($ulb in @(@(1278, 118, 24, 22), @(1312, 108, 20, 24), @(1356, 112, 22, 20), @(1406, 122, 22, 20))) {
    $g.FillRectangle($clearBrush, $ulb[0], $ulb[1], $ulb[2], $ulb[3])
}

# Upper-Right Steep Diagonal Valley Cutout (x=1495..1740, y=95..225) + 3 stair-like cubic notches
$urWedge = [System.Drawing.PointF[]]@(
    (New-Object System.Drawing.PointF(1742, 118)),
    (New-Object System.Drawing.PointF(1742, 148)),
    (New-Object System.Drawing.PointF(1512, 228)),
    (New-Object System.Drawing.PointF(1498, 208))
)
$g.FillPolygon($clearBrush, $urWedge)
foreach ($urb in @(@(1665, 106, 24, 26), @(1612, 132, 26, 26), @(1558, 160, 24, 26))) {
    $g.FillRectangle($clearBrush, $urb[0], $urb[1], $urb[2], $urb[3])
}

# Signature Bold Foreground Hill Arch (28 px thick: (1245,315) -> (1455,245) -> (1710,305))
$g.DrawBezier($hillPenBold, 1242, 316, 1360, 232, 1560, 232, 1714, 306)
# 6 chunky stepped orthogonal rectangular cubic house blocks along foreground hill arch (ZERO triangles!)
foreach ($fb in @(
    @(1296, 250, 24, 28), @(1332, 230, 28, 32), @(1374, 218, 26, 36),
    @(1416, 214, 30, 34), @(1464, 216, 26, 32), @(1508, 226, 28, 30)
)) {
    $g.FillRectangle($clearBrush, $fb[0], $fb[1], $fb[2], $fb[3])
}

# HUGE Bold Edge-Breaking "عمّان" Cutout (194 px bold Arabic fitting cleanly inside 520px square while breaking bottom y=560)
$fCrest = New-Object System.Drawing.Font("Segoe UI", 194, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString($AR_AMMAN, $fCrest, $clearBrush, (New-Object System.Drawing.RectangleF(1220, 366, 524, 224)), (Make-RTLFormat))

$hillPenBold.Dispose(); $hillPenMed.Dispose()
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceOver

# Left Side (x=20..1165): Extra-heavy bold "الباص" (260 px) over "سريع التردد" (140 px)
$fTop = New-Object System.Drawing.Font("Segoe UI", 260, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fBot = New-Object System.Drawing.Font("Segoe UI", 140, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$sfRight = Make-RTLFormat ([System.Drawing.StringAlignment]::Near)
$g.DrawString($AR_ALBAS, $fTop, $whiteBrush, (New-Object System.Drawing.RectangleF(20, 22, 1135, 312)), $sfRight)
$g.DrawString($AR_SARE3, $fBot, $whiteBrush, (New-Object System.Drawing.RectangleF(20, 355, 1135, 200)), $sfRight)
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
# FIX 3: Exact Coordinate-Traced Amman Skyline (4096 x 1024 px)
#   Mapped linearly to Y = +1.05 .. +5.78 m (span 4.73 m), Z = 0.30 .. 1.54 m (span 1.24 m)
# ==============================================================================
function Build-TracedAmmanSkyline([string]$fileName, [bool]$isCurb) {
    $W = 4096; $H = 1024
    $yMin = 1.05; $yMax = 5.78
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
            @(($y1 + $ny), ($z1 + $nz)), @(($y2 + $ny), ($z2 + $nz)),
            @(($y2 - $ny), ($z2 - $nz)), @(($y1 - $ny), ($z1 - $nz))
        )
    }

    # 1. Lower Continuous Horizontal Stripe & Pavilion Base (Y = 1.05 .. 1.78)
    FillWorldRect 1.05 1.26 0.415 0.440
    FillWorldPoly @(@(1.26, 0.415), @(1.76, 0.415), @(1.76, 0.445), @(1.26, 0.445))
    # BRT Shelter Pavilion: low-pitched triangular gable roof + 3 straight vertical pillars + diagonal right strut
    FillWorldPoly @(@(1.18, 0.575), @(1.46, 0.665), @(1.73, 0.585), @(1.71, 0.560), @(1.20, 0.560))
    foreach ($py in @(1.265, 1.430, 1.595)) {
        FillWorldRect ($py - 0.018) ($py + 0.018) 0.440 0.565
    }
    DrawWorldBeam 1.61 0.56 1.72 0.47 0.024

    # 2. King Abdullah Mosque (Wide Shallow Dome + Twin Minarets Touching Beltline Z=1.20, Y = 1.66 .. 2.28)
    FillWorldPoly @(
        @(1.66, 0.415), @(1.76, 0.415), @(2.10, 0.405), @(2.15, 0.320), @(2.28, 0.320),
        @(2.28, 0.720), @(1.77, 0.720), @(1.74, 0.620), @(1.66, 0.540)
    )
    # Wide Shallow Mosque Dome (center 1.94, 0.71, rx=0.175, rz=0.155 -> peaks at Z=0.865)
    $mDome = @()
    for ($k = 0; $k -le 36; $k++) {
        $ang = [Math]::PI * ($k / 36.0)
        $mDome += ,@( (1.94 - 0.175 * [Math]::Cos($ang)), (0.71 + 0.155 * [Math]::Sin($ang)) )
    }
    FillWorldPoly $mDome
    # Thin vertical needle finial Z = 0.865..0.905
    FillWorldRect 1.934 1.946 0.860 0.905
    # Inner Pointed Turret (Y = 2.08..2.16, balcony 0.93..0.96, conical spire peaking at 2.12, 1.03)
    FillWorldRect 2.095 2.145 0.72 0.935
    FillWorldRect 2.070 2.170 0.930 0.960
    FillWorldPoly @(@(2.085, 0.955), @(2.155, 0.955), @(2.120, 1.030))
    # Tall Beltline Minaret (Y = 2.18..2.29, gallery 1.11..1.165, cap touching Z=1.200!)
    FillWorldRect 2.200 2.270 0.320 1.115
    FillWorldRect 2.170 2.300 1.110 1.165
    FillWorldRect 2.190 2.280 1.160 1.200

    # 3. Abdoun Cable-Stayed Bridge + Bold Leaning Y-Pylon + Central Hill Dome (Y = 2.68 .. 4.38)
    # Left Mast Peak poking above top-rear of rear wheel arch
    FillWorldPoly @(@(2.64, 0.94), @(2.78, 1.09), @(2.86, 1.06), @(2.75, 0.90))
    # Crisp Straight White Stay-Cable Criss-Cross Lattice (0.015 m strokes)
    DrawWorldBeam 2.81 1.07 3.50 0.56 0.015
    DrawWorldBeam 2.76 1.01 3.34 0.56 0.015
    DrawWorldBeam 3.48 1.11 3.18 0.56 0.015
    DrawWorldBeam 3.54 0.98 3.31 0.56 0.015
    DrawWorldBeam 3.60 0.84 3.44 0.56 0.015
    # Horizontal Bridge Deck Strip tying all cable bases together
    FillWorldPoly @(@(3.20, 0.530), @(3.68, 0.540), @(3.68, 0.565), @(3.20, 0.555))
    # Right-Side Fan Cables (from Main Tower Top to Right Pylon)
    DrawWorldBeam 3.58 1.19 4.35 0.90 0.015
    DrawWorldBeam 3.63 1.07 4.32 0.82 0.015
    DrawWorldBeam 3.68 0.95 4.30 0.75 0.015

    # Main Left Leaning Pylon Arm (Starts Flush at Z=1.20 Beltline down to Z=0.335!)
    FillWorldPoly @(@(3.43, 1.200), @(3.55, 1.200), @(3.94, 0.335), @(3.82, 0.335))
    # Right Leaning Pylon Arm (converging toward left arm at bottom skirt Z=0.345)
    FillWorldPoly @(@(4.31, 1.135), @(4.40, 1.110), @(4.13, 0.345), @(4.03, 0.345))

    # Solid Central Rounded Amphitheater / Citadel Hill Mass (Y = 3.74..4.30, Z = 0.46..1.04)
    FillWorldPoly @(
        @(3.74, 0.45), @(4.30, 0.47), @(4.26, 0.92), @(4.22, 1.01),
        @(4.04, 1.04), @(3.84, 0.98), @(3.82, 0.88), @(3.76, 0.88)
    )

    # Sweeping Continuous Lower White Cityscape Ribbon (clean 0.09-0.11 m crimson skirt margin!)
    FillWorldPoly @(
        @(3.22, 0.435), @(3.76, 0.450), @(4.42, 0.480), @(5.66, 0.545),
        @(5.66, 0.620), @(4.42, 0.560), @(3.76, 0.520), @(3.22, 0.500)
    )

    # 4. Citadel Twin Columns + Slender Tower + Curved Abdali Sail Skyscraper + Sharp Rear Tail (Y = 4.35 .. 5.76)
    FillWorldPoly @(@(4.35, 0.480), @(5.64, 0.545), @(5.64, 1.020), @(4.35, 1.020))
    # Twin Citadel / Temple of Hercules Columns + Tilted Thick Stone Lintel
    FillWorldRect 4.53 4.63 0.98 1.435
    FillWorldRect 4.78 4.88 0.98 1.475
    FillWorldPoly @(@(4.50, 1.445), @(4.91, 1.505), @(4.91, 1.420), @(4.50, 1.365))
    # Slender Mid-Rear Tower (Y = 5.00..5.12, Z = 1.35 w/ smooth beveled/rounded top)
    FillWorldRect 5.00 5.12 0.98 1.29
    $slCap = @()
    for ($k = 0; $k -le 10; $k++) {
        $ang = [Math]::PI * ($k / 10.0)
        $slCap += ,@( (5.06 - 0.06 * [Math]::Cos($ang)), (1.29 + 0.06 * [Math]::Sin($ang)) )
    }
    FillWorldPoly $slCap
    # Curved Abdali Sail Skyscraper (Y = 5.22..5.56, Z=1.45 forward -> smooth quarter-ellipse down to 1.12!)
    $sail = @(@(5.22, 0.53), @(5.56, 0.54), @(5.56, 1.12))
    for ($k = 0; $k -le 24; $k++) {
        $ang = ([Math]::PI * 0.5) * ($k / 24.0)
        $sail += ,@( (5.22 + 0.34 * [Math]::Cos($ang)), (1.12 + 0.33 * [Math]::Sin($ang)) )
    }
    FillWorldPoly $sail
    # Sharp Diagonal Rear Tail Fin (Y = 5.56..5.76, Z = 0.54..0.88)
    FillWorldPoly @(@(5.56, 0.540), @(5.76, 0.880), @(5.56, 0.850))

    # ==========================================================================
    # Step B — Punch Clean Transparent Alpha Cutouts (SourceCopy, alpha = 0)
    # ==========================================================================
    $g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy

    function ClearWorldRect([float]$ya, [float]$yb, [float]$za, [float]$zb) {
        $pa = ToPx $ya $zb; $pb = ToPx $yb $za
        $rx = [Math]::Min($pa[0], $pb[0]); $rw = [Math]::Abs($pb[0] - $pa[0])
        $ry = [Math]::Min($pa[1], $pb[1]); $rh = [Math]::Abs($pb[1] - $pa[1])
        $g.FillRectangle($clearBrush, $rx, $ry, $rw, $rh)
    }

    # Crisp crimson vertical slots between Citadel columns, slender tower & Abdali tower
    ClearWorldRect 4.63 4.78 0.98 1.39
    ClearWorldRect 4.88 5.00 1.02 1.48
    ClearWorldRect 5.12 5.22 1.02 1.48
    # Inverted-trapezoid crimson cutout between lower Y-pylon legs (Y=3.91..4.05, Z=0.34..0.455)
    ClearWorldRect 3.91 4.05 0.32 0.455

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

    # Strict alpha=0 clip below Z_skirt_safe(y) and past Y = +5.77 m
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
    ClearWorldRect 5.77 ($yMax + 0.2) ($zMin - 0.1) ($zMax + 0.1)

    Save-Canvas $bmp $g $fileName
}

Build-TracedAmmanSkyline "decal_skyline_driver.png" $false
Build-TracedAmmanSkyline "decal_skyline_curb.png"   $true

# ==============================================================================
# FIX 2 (M2.1 Pass 3d): decal_mudflap_kinglong.png (512 x 256 px RGBA)
#   Exact authentic King Long hollow oval + swept wing / "人" emblem (#E6E8EC)
# ==============================================================================
$bmp, $g = New-Canvas 512 256
$klBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 230, 232, 236))
$cx = 256.0; $cy = 128.0; $sc = 182.0

# 1. Outer oval ring (semi-axes 1.00 x 0.62) minus hollow inner oval (0.86 x 0.49)
$g.FillEllipse($klBrush, ($cx - 1.00 * $sc), ($cy - 0.62 * $sc), (2.00 * $sc), (1.24 * $sc))
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
$g.FillEllipse($clearBrush, ($cx - 0.86 * $sc), ($cy - 0.49 * $sc), (1.72 * $sc), (0.98 * $sc))
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceOver

# 2. Inner sculpted King Long swept wing / "人" motif (exact M1_Brand_Emblems3D normalized coords)
$wingNorm = @(
    @(-0.24,  0.34), @( 0.18,  0.34), @(-0.10,  0.06), @( 0.20,  0.06),
    @( 0.34,  0.01), @( 0.76, -0.30), @( 0.42, -0.52), @(-0.14, -0.07),
    @(-0.30, -0.04), @(-0.68, -0.03), @(-0.46,  0.16)
)
$wingPts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
foreach ($p in $wingNorm) {
    $wingPts.Add((New-Object System.Drawing.PointF(($cx + $p[0] * $sc), ($cy - $p[1] * $sc))))
}
$g.FillPolygon($klBrush, $wingPts.ToArray())
$klBrush.Dispose()
Save-Canvas $bmp $g "decal_mudflap_kinglong.png"

# ==============================================================================
# STEP 0 (M2.2 Pass 1): decal_amman_side.png (1024 x 880 px RGBA)
#   Oversized overlapping stacked lockup: ultra-bold "عمّان" behind + 26px
#   transparent knockout gap + tall condensed "AMMAN" in front!
# ==============================================================================
$bmp, $g = New-Canvas 1024 880

# 1. Top Layer (Behind): Giant ultra-bold connected RTL "عمّان" (~370 px, y=30..530)
$fAmmanAr = New-Object System.Drawing.Font("Segoe UI", 370, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString($AR_AMMAN, $fAmmanAr, $whiteBrush, (New-Object System.Drawing.RectangleF(40, 10, 944, 520)), (Make-RTLFormat))
$fAmmanAr.Dispose()

# 2. Build GraphicsPath for tall condensed "AMMAN" overlapping ~85 px into bottom of "عمّان"
#    Draw via GraphicsPath stretched horizontally to match "عمّان" width (x=85..939, y=435..835)
$gp = New-Object System.Drawing.Drawing2D.GraphicsPath
$ff = New-Object System.Drawing.FontFamily("Impact")
$sfCenter = Make-LTRFormat
$gp.AddString("AMMAN", $ff, [int][System.Drawing.FontStyle]::Regular, 340.0, (New-Object System.Drawing.PointF(512, 640)), $sfCenter)
# Scale path bounds cleanly into x=85..939 (w=854), y=435..835 (h=400)
$b = $gp.GetBounds()
$sx = 854.0 / [Math]::Max($b.Width, 1.0)
$sy = 400.0 / [Math]::Max($b.Height, 1.0)
$matP = New-Object System.Drawing.Drawing2D.Matrix
$matP.Translate(85.0, 435.0)
$matP.Scale($sx, $sy)
$matP.Translate(-$b.X, -$b.Y)
$gp.Transform($matP)
$matP.Dispose()

# 3. Knockout Cutout Stroke (CompositingMode.SourceCopy, alpha=0, 26 px thick)
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
$koPen = New-Object System.Drawing.Pen([System.Drawing.Color]::Transparent, 28.0)
$koPen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$g.DrawPath($koPen, $gp)
$g.FillPath($clearBrush, $gp)
$koPen.Dispose()

# 4. Crisp White "AMMAN" centered cleanly inside the knockout border
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceOver
$g.FillPath($whiteBrush, $gp)

$gp.Dispose(); $ff.Dispose(); $sfCenter.Dispose()
Save-Canvas $bmp $g "decal_amman_side.png"

Write-Host "ALL BRANDING PNG TEXTURES GENERATED!"
