Add-Type -AssemblyName System.Drawing

$outDir = "C:\BRT Project\assets\textures\branding"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function U($s) { return [System.Text.RegularExpressions.Regex]::Unescape($s) }

$AR_AMMAN    = U "\u0639\u0645\u0651\u0627\u0646"
$AR_ALBAS    = U "\u0627\u0644\u0628\u0627\u0635"
$AR_SARE3    = U "\u0633\u0631\u064a\u0639 \u0627\u0644\u062a\u0631\u062f\u062f"
$AR_JORDAN   = U "\u0627\u0644\u0623\u0631\u062f\u0646"
$AR_MARKAZIA = U "\u0627\u0644\u0645\u0631\u0643\u0632\u064a\u0629"
$STR_GURSEL  = U "G\u00dcRSEL"

function New-Canvas([int]$w, [int]$h) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.Clear([System.Drawing.Color]::Transparent)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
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
# 1. decal_amman_brt_crest.png (1024 x 512)
#    Left 58%: Stacked RTL "الباص" over "سريع التردد"
#    Right 38%: Official Greater Amman Municipality Square Crest
#               (3 overlapping smooth curved hills + stepped cubic limestone houses
#                + bold negative-space "عمّان" — ZERO pyramid triangles!)
# ==============================================================================
$bmp, $g = New-Canvas 1024 512

# Right white square emblem (x = 626..996, y = 68..438 -> 370 x 370 px)
$sqX = 626; $sqY = 68; $sqS = 370
$g.FillRectangle($whiteBrush, $sqX, $sqY, $sqS, $sqS)

# Carve authentic negative-space curved Amman hills + cubic limestone rooftops
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
$hillPen1 = New-Object System.Drawing.Pen([System.Drawing.Color]::Transparent, 18)
$hillPen2 = New-Object System.Drawing.Pen([System.Drawing.Color]::Transparent, 14)

# Top edge stepped cubic skyline cutouts (orthogonal boxy limestone rooftops, ZERO triangles!)
$g.FillRectangle($clearBrush, $sqX + 0,   $sqY, 36, 48)
$g.FillRectangle($clearBrush, $sqX + 36,  $sqY, 26, 26)
$g.FillRectangle($clearBrush, $sqX + 108, $sqY, 38, 30)
$g.FillRectangle($clearBrush, $sqX + 146, $sqY, 24, 16)
$g.FillRectangle($clearBrush, $sqX + 236, $sqY, 44, 34)
$g.FillRectangle($clearBrush, $sqX + 324, $sqY, 46, 52)

# 3 overlapping smooth curved hilltop arcs sweeping across upper 56% of square
$g.DrawBezier($hillPen2, $sqX - 10, $sqY + 135, $sqX + 70,  $sqY + 62,  $sqX + 165, $sqY + 68,  $sqX + 245, $sqY + 148)
$g.DrawBezier($hillPen2, $sqX + 135, $sqY + 145, $sqX + 220, $sqY + 58,  $sqX + 305, $sqY + 66,  $sqX + 382, $sqY + 138)
$g.DrawBezier($hillPen1, $sqX - 12, $sqY + 210, $sqX + 95,  $sqY + 115, $sqX + 275, $sqY + 115, $sqX + 382, $sqY + 210)

# Small orthogonal stepped cubic house cutouts perched along the curved hill crests
foreach ($box in @(
    @(46, 86, 22, 16), @(74, 72, 26, 22), @(106, 80, 18, 16),
    @(176, 138, 28, 20), @(210, 128, 22, 24), @(142, 148, 24, 18),
    @(246, 78, 26, 18), @(278, 68, 22, 22), @(306, 86, 20, 16)
)) {
    $g.FillRectangle($clearBrush, $sqX + $box[0], $sqY + $box[1], $box[2], $box[3])
}

# Lower 44%: Bold negative-space stylized "عمّان" carved cleanly from bottom of white square
$fCrest = New-Object System.Drawing.Font("Segoe UI", 116, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString($AR_AMMAN, $fCrest, $clearBrush, (New-Object System.Drawing.RectangleF(($sqX + 8), ($sqY + 218), ($sqS - 16), 152)), (Make-RTLFormat))

$hillPen1.Dispose(); $hillPen2.Dispose()
$g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceOver

# Left 58%: Bold stacked connected RTL Arabic "الباص" over "سريع التردد"
$fTop = New-Object System.Drawing.Font("Segoe UI", 156, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fBot = New-Object System.Drawing.Font("Segoe UI", 88, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$sfRight = Make-RTLFormat ([System.Drawing.StringAlignment]::Near)
$g.DrawString($AR_ALBAS, $fTop, $whiteBrush, (New-Object System.Drawing.RectangleF(24, 74, 578, 188)), $sfRight)
$g.DrawString($AR_SARE3, $fBot, $whiteBrush, (New-Object System.Drawing.RectangleF(24, 272, 578, 136)), $sfRight)
Save-Canvas $bmp $g "decal_amman_brt_crest.png"

# ==============================================================================
# Helper: Draw Official GÜRSEL Mark (Road-Wedge Circle + 10-deg Slanted GÜRSEL)
# ==============================================================================
function Draw-GurselLogo($g, [float]$x0, [float]$y0, [float]$hBox) {
    $diam = $hBox * 0.78
    $cy = $y0 + $hBox * 0.50
    $cx = $x0 + $diam * 0.56
    $r = $diam * 0.50

    # Solid crisp white circle
    $g.FillEllipse($whiteBrush, $cx - $r, $cy - $r, $diam, $diam)

    # Sharp transparent diagonal road-wedge slice from bottom-left (~225 deg) tapering to upper-right (~35 deg)
    $oldMode = $g.CompositingMode
    $g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
    $wedge = [System.Drawing.PointF[]]@(
        (New-Object System.Drawing.PointF(($cx - $r * 0.92), ($cy + $r * 0.52))),
        (New-Object System.Drawing.PointF(($cx - $r * 0.36), ($cy + $r * 0.98))),
        (New-Object System.Drawing.PointF(($cx + $r * 0.78), ($cy - $r * 0.44))),
        (New-Object System.Drawing.PointF(($cx + $r * 0.62), ($cy - $r * 0.62)))
    )
    $g.FillPolygon($clearBrush, $wedge)
    $g.CompositingMode = $oldMode

    # Bold, clean, 10-deg right-italicized geometric uppercase GÜRSEL
    $oldTx = $g.Transform
    $textX = $x0 + $diam * 1.18
    $mat = New-Object System.Drawing.Drawing2D.Matrix
    $mat.Translate($textX, $cy)
    $mat.Shear(-0.176, 0.0)   # ~10 deg forward italic slant
    $g.Transform = $mat
    $fGur = New-Object System.Drawing.Font("Arial", [float]($hBox * 0.56), [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
    $sfL = Make-LTRFormat ([System.Drawing.StringAlignment]::Near)
    $g.DrawString($STR_GURSEL, $fGur, $whiteBrush, (New-Object System.Drawing.RectangleF(0.0, [float](-$hBox * 0.46), [float]($hBox * 3.5), [float]($hBox * 0.92))), $sfL)
    $g.Transform = $oldTx
}

# 2a. decal_gursel.png (1024 x 256)
$bmp, $g = New-Canvas 1024 256
Draw-GurselLogo $g 24 18 220
Save-Canvas $bmp $g "decal_gursel.png"

# 2b. decal_autobus.png (1024 x 256) — Sleek clean upright lowercase "autobus"
$bmp, $g = New-Canvas 1024 256
$fAut = New-Object System.Drawing.Font("Segoe UI Semibold", 156, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
# Draw with ~4% subtle letter tracking
$word = "autobus"
$chars = $word.ToCharArray()
$totW = 0.0
$widths = @()
foreach ($ch in $chars) {
    $sz = $g.MeasureString($ch.ToString(), $fAut, 1000, [System.Drawing.StringFormat]::GenericTypographic)
    $widths += $sz.Width
    $totW += $sz.Width + 10.0
}
$totW -= 10.0
$curX = (1024.0 - $totW) * 0.5
for ($i = 0; $i -lt $chars.Length; $i++) {
    $g.DrawString($chars[$i].ToString(), $fAut, $whiteBrush, $curX, 26, [System.Drawing.StringFormat]::GenericTypographic)
    $curX += $widths[$i] + 10.0
}
Save-Canvas $bmp $g "decal_autobus.png"

# 2c. decal_gursel_autobus.png (1536 x 256) — Combined lockup for Driver forward panel
$bmp, $g = New-Canvas 1536 256
Draw-GurselLogo $g 20 26 204
$fAutC = New-Object System.Drawing.Font("Segoe UI Semibold", 128, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString("autobus", $fAutC, $whiteBrush, (New-Object System.Drawing.RectangleF(960, 26, 550, 204)), (Make-LTRFormat))
Save-Canvas $bmp $g "decal_gursel_autobus.png"

# ==============================================================================
# 3. Exact True-to-Photo Rear Amman Skyline Silhouette (4096 x 1024)
#    decal_skyline_curb.png & decal_skyline_driver.png
# ==============================================================================
function Build-ExactAmmanSkyline([string]$fileName, [bool]$isCurb, [float]$yMin, [float]$yMax, [float]$zMin, [float]$zMax) {
    $W = 4096; $H = 1024
    $bmp, $g = New-Canvas $W $H

    function ZSkirtSafe([float]$y) {
        if ($y -le 3.23) { return 0.320 }
        return 0.320 + (($y - 3.23) / (5.99 - 3.23)) * 0.105
    }

    function ToPx([float]$y, [float]$z) {
        if ($isCurb) { $u = ($yMax - $y) / ($yMax - $yMin) }
        else         { $u = ($y - $yMin) / ($yMax - $yMin) }
        $v = ($z - $zMin) / ($zMax - $zMin)
        return @(($u * $W), ((1.0 - $v) * $H))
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

    function DrawWorldLine($pen, [float]$y1, [float]$z1, [float]$y2, [float]$z2) {
        $p1 = ToPx $y1 $z1; $p2 = ToPx $y2 $z2
        $g.DrawLine($pen, [float]$p1[0], [float]$p1[1], [float]$p2[0], [float]$p2[1])
    }

    # --- Base connection line ahead of rear wheel arch (connects cleanly into Z=0.425 pinstripe!) ---
    FillWorldRect ($yMin + 0.02) 2.18 0.413 0.442

    # --- LANDMARK 1: Open-Pillar BRT Pavilion / Shelter (Y = 1.20 .. 1.72 m) ---
    # Sleek wide trapezoid canopy roof (Z = 0.56..0.65)
    FillWorldPoly @(@(1.20, 0.58), @(1.72, 0.56), @(1.66, 0.65), @(1.26, 0.65))
    # 3 slender vertical white pillars with crisp transparent crimson gaps between them
    FillWorldRect 1.28 1.325 0.42 0.59
    FillWorldRect 1.44 1.485 0.42 0.59
    FillWorldRect 1.60 1.645 0.42 0.59
    # Small stepped white base connecting pavilion into mosque
    FillWorldPoly @(@(1.66, 0.42), @(1.76, 0.42), @(1.76, 0.58), @(1.68, 0.52))

    # --- LANDMARK 2: King Abdullah Mosque Dome & Tall Capped Minaret (Y = 1.70 .. 2.26 m) ---
    # Mosque base drum
    FillWorldRect 1.72 2.14 0.42 0.58
    # Broad smooth semicircular white mosque dome (Y = 1.72..2.06, Z = 0.56..0.88)
    $mDome = @()
    for ($k = 0; $k -le 18; $k++) {
        $ang = [Math]::PI * ($k / 18.0)
        $mDome += ,@( (1.89 - 0.17 * [Math]::Cos($ang)), (0.57 + 0.30 * [Math]::Sin($ang)) )
    }
    FillWorldPoly $mDome
    # Tiny sharp finial spike on top of dome
    FillWorldPoly @(@(1.882, 0.86), @(1.898, 0.86), @(1.890, 0.935))
    # Narrower pointed secondary dome / minaret tip (Y = 2.04, Z = 0.98)
    FillWorldPoly @(@(1.99, 0.54), @(2.09, 0.54), @(2.07, 0.86), @(2.04, 0.985), @(2.01, 0.86))
    # Tall slender vertical minaret spire with wider rectangular balcony cap (Y = 2.15..2.26, Z = 1.15)
    FillWorldRect 2.175 2.225 0.42 1.07
    FillWorldRect 2.148 2.252 0.96 1.015  # wider rectangular balcony cap
    FillWorldPoly @(@(2.175, 1.07), @(2.225, 1.07), @(2.200, 1.155))  # spire tip

    # --- LANDMARK 3: Sweeping Abdoun Cable-Stayed Bridge & Tilted Y-Pylon (Y = 2.55 .. 4.32 m) ---
    # Clean crimson margin kept along lower skirt behind rear arch (base of bridge deck/blocks at Z ~ 0.50..0.54!)
    $cablePen = New-Object System.Drawing.Pen([System.Drawing.Color]::White, 12)
    $deckPen  = New-Object System.Drawing.Pen([System.Drawing.Color]::White, 22)

    # Sweeping curved bridge deck arching over rear wheel arch crown into pylon
    DrawWorldLine $deckPen 2.48 0.98 2.95 1.07
    DrawWorldLine $deckPen 2.95 1.07 3.55 0.88
    DrawWorldLine $deckPen 3.55 0.88 4.18 0.64

    # Iconic thick tilted Y-pylon legs leaning ~20 deg (ONLY legs dipping down to Z_skirt_safe + 0.01 m!)
    $zLegL = (ZSkirtSafe 3.45) + 0.012
    $zLegR = (ZSkirtSafe 3.86) + 0.012
    # Left tilted pylon leg -> rising to pylon apex (3.62, 1.14)
    FillWorldPoly @(@(3.40, $zLegL), @(3.50, $zLegL), @(3.66, 1.13), @(3.58, 1.15))
    # Right tilted pylon leg -> rising to pylon apex (3.62, 1.14)
    FillWorldPoly @(@(3.76, $zLegR), @(3.86, $zLegR), @(3.66, 1.13), @(3.58, 1.13))

    # Diagonal stay-cable fan radiating cleanly across open crimson negative space!
    foreach ($tPt in @(
        @(2.62, 1.02), @(2.78, 1.05), @(2.96, 1.06), @(3.14, 1.01), @(3.32, 0.95),
        @(3.85, 0.76), @(4.02, 0.70), @(4.16, 0.64)
    )) {
        DrawWorldLine $cablePen 3.62 1.13 $tPt[0] $tPt[1]
    }

    # Broad rounded central dome / amphitheater silhouette (Y = 3.74..4.24, Z = 0.52..1.05) — keeps crimson skirt below!
    $cDome = @(@(3.74, 0.52), @(4.24, 0.52))
    for ($k = 0; $k -le 16; $k++) {
        $ang = [Math]::PI * ($k / 16.0)
        $cDome += ,@( (3.99 + 0.25 * [Math]::Cos($ang)), (0.68 + 0.37 * [Math]::Sin($ang)) )
    }
    FillWorldPoly $cDome

    # Second slender tilted bridge mast rising beside dome (Y = 4.28, Z = 1.12)
    FillWorldPoly @(@(4.24, 0.52), @(4.30, 0.52), @(4.34, 1.12), @(4.29, 1.13))
    DrawWorldLine $cablePen 4.31 1.11 3.92 0.72
    DrawWorldLine $cablePen 4.31 1.11 4.10 0.66
    $cablePen.Dispose(); $deckPen.Dispose()

    # --- LANDMARK 4: Twin Citadel Pillars + Slender Tower + Curved Abdali Sail Skyscraper (Y = 4.40 .. 5.74 m) ---
    # Lower stepped white cityscape base strictly ABOVE crimson skirt margin (Z >= Z_skirt_safe + 0.085 m!)
    $zBase4a = (ZSkirtSafe 4.42) + 0.085
    $zBase4b = (ZSkirtSafe 5.56) + 0.085
    FillWorldPoly @(@(4.42, $zBase4a), @(5.56, $zBase4b), @(5.56, 0.78), @(4.42, 0.78))

    # Twin Citadel / Temple of Hercules Pillars (Y = 4.50..4.92, rising to Z = 1.46 m w/ crisp vertical crimson gap!)
    FillWorldRect 4.50 4.66 0.74 1.40  # Left column
    FillWorldRect 4.76 4.92 0.74 1.44  # Right column (0.10 m crisp vertical crimson gap between columns!)
    # Slightly tilted thick rectangular stone lintel beam bridging the two columns
    FillWorldPoly @(@(4.46, 1.37), @(4.96, 1.43), @(4.95, 1.495), @(4.45, 1.435))

    # Slender Mid-Rear Tower (Y = 4.98..5.14, gently rounded top peaking ~Z = 1.32 m)
    FillWorldRect 4.99 5.14 0.74 1.25
    $slCap = @()
    for ($k = 0; $k -le 8; $k++) {
        $ang = [Math]::PI * ($k / 8.0)
        $slCap += ,@( (5.065 - 0.075 * [Math]::Cos($ang)), (1.25 + 0.072 * [Math]::Sin($ang)) )
    }
    FillWorldPoly $slCap

    # Curved Sail / Fin-Shaped Abdali Skyscraper (Y = 5.20..5.56, Z = 1.44 forward sloping smoothly convex toward rear!)
    $sailPts = @(@(5.20, 0.74), @(5.56, 0.74), @(5.56, 1.06))
    for ($k = 0; $k -le 12; $k++) {
        $t = $k / 12.0  # 0 at rear (5.56) -> 1 at forward peak (5.20)
        $yy = 5.56 - 0.36 * $t
        $zz = 1.06 + 0.38 * [Math]::Pow([Math]::Sin($t * [Math]::PI * 0.5), 0.75)
        $sailPts += ,@($yy, $zz)
    }
    FillWorldPoly $sailPts

    # Sharp Angled Rear Tail Sweep (Y = 5.56..5.74, sleek diagonal upward-sweeping white fin above skirt!)
    $zTailBot = (ZSkirtSafe 5.56) + 0.085
    $zTailTip = (ZSkirtSafe 5.73) + 0.14
    FillWorldPoly @(@(5.55, $zTailBot), @(5.73, $zTailTip), @(5.73, 0.88), @(5.55, 0.76))

    # ==========================================================================
    # CRITICAL ALPHA = 0 CUTOUTS (Wheel arch, markers, fuel hatch, dark louver slots, skirt slope!)
    # ==========================================================================
    $g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy

    # Rear Wheel Arch cutout (R = 0.565 m at Y=2.68, Z=0.48)
    $archCut = New-Object System.Collections.Generic.List[System.Drawing.PointF]
    $p0 = ToPx (2.68 - 0.565) 0.30; $archCut.Add((New-Object System.Drawing.PointF($p0[0], $p0[1])))
    for ($k = 0; $k -le 32; $k++) {
        $ang = [Math]::PI - [Math]::PI * ($k / 32.0)
        $pt = ToPx (2.68 + 0.565 * [Math]::Cos($ang)) (0.48 + 0.565 * [Math]::Sin($ang))
        $archCut.Add((New-Object System.Drawing.PointF($pt[0], $pt[1])))
    }
    $p1 = ToPx (2.68 + 0.565) 0.30; $archCut.Add((New-Object System.Drawing.PointF($p1[0], $p1[1])))
    $g.FillPolygon($clearBrush, $archCut.ToArray())

    function ClearWorldRect([float]$ya, [float]$yb, [float]$za, [float]$zb) {
        $pa = ToPx $ya $zb; $pb = ToPx $yb $za
        $rx = [Math]::Min($pa[0], $pb[0]); $rw = [Math]::Abs($pb[0] - $pa[0])
        $ry = [Math]::Min($pa[1], $pb[1]); $rh = [Math]::Abs($pb[1] - $pa[1])
        $g.FillRectangle($clearBrush, $rx, $ry, $rw, $rh)
    }

    # Crisp transparent vertical gap between Twin Citadel columns all the way down to base
    ClearWorldRect 4.66 4.76 0.78 1.38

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
        ClearWorldRect 0.89 1.01 0.40 0.46
        ClearWorldRect 4.04 4.16 0.45 0.51
        $pitch = (1.12 - 0.50) / 15.0
        foreach ($yc in @(4.825, 5.175)) {
            for ($k = 0; $k -lt 15; $k++) {
                $zs = 0.50 + ($k + 0.5) * $pitch
                ClearWorldRect ($yc - 0.15) ($yc + 0.15) ($zs - $pitch * 0.28) ($zs + $pitch * 0.28)
            }
        }
    }

    # Strict alpha=0 clip below Z_skirt_safe(y) and past Y = +5.74 m!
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
    ClearWorldRect 5.74 ($yMax + 0.2) ($zMin - 0.1) ($zMax + 0.1)

    Save-Canvas $bmp $g $fileName
}

Build-ExactAmmanSkyline "decal_skyline_curb.png"   $true  0.62 5.76 0.32 1.52
Build-ExactAmmanSkyline "decal_skyline_driver.png" $false 0.92 5.76 0.32 1.55

Write-Host "ALL PASS 8c BRANDING PNG TEXTURES GENERATED!"
