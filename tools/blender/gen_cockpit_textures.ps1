Add-Type -AssemblyName System.Drawing

$outDir = "C:\BRT Project\assets\textures\cockpit"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function New-Img24([int]$w, [int]$h, [System.Drawing.Color]$bg) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.Clear($bg)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
    return @($bmp, $g)
}

function Save-Png($bmp, $g, [string]$name) {
    $path = Join-Path $outDir $name
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Host "Saved $name"
}

function Make-SF($align = [System.Drawing.StringAlignment]::Center) {
    $sf = New-Object System.Drawing.StringFormat
    $sf.FormatFlags = [System.Drawing.StringFormatFlags]::NoWrap
    $sf.Alignment = $align
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    return $sf
}

$wBr = [System.Drawing.Brushes]::White
$sfC = Make-SF ([System.Drawing.StringAlignment]::Center)
$sfL = Make-SF ([System.Drawing.StringAlignment]::Near)
$sfR = Make-SF ([System.Drawing.StringAlignment]::Far)

# ==============================================================================
# 1. cockpit_gauge_cluster.png (1024 x 440) — Exact King Long Cluster (image_de487a.jpg)
#    Left:  Large Tachometer (0-30 x100 RPM) + 2 lower Air Pressure 1 & 2 mini dials
#    Center: Wide dark TFT LCD (D, 0 km/h, 8.5 bar, Amman BRT, ODO) + 6 warning LEDs below
#    Right: Large Speedometer (0-120 km/h) + 2 lower Fuel & Coolant Temp mini dials
# ==============================================================================
$bmp, $g = New-Img24 1024 440 ([System.Drawing.Color]::FromArgb(24, 26, 30))

$ringPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(182, 188, 196), 5)
$subPen  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(128, 134, 142), 3)
$tickMaj = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(242, 245, 250), 3.5)
$tickMin = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(165, 172, 180), 2)
$redPen  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(245, 32, 32), 6)
$redPen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$redPen.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
$redThin = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(245, 32, 32), 4)
$redThin.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
$grnArc  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(28, 212, 92), 9)
$redArc  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(230, 32, 32), 9)
$dialBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(11, 13, 17))
$hubBr   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(58, 62, 68))
$fDial   = New-Object System.Drawing.Font("Arial", 22, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fSub    = New-Object System.Drawing.Font("Arial", 15, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fMini   = New-Object System.Drawing.Font("Arial", 13, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

function Draw-MainDial($g, [float]$cx, [float]$cy, [float]$r, [string[]]$labels, [string]$unit, [float]$needleDeg, [bool]$isTach) {
    $g.FillEllipse($dialBr, ($cx - $r), ($cy - $r), ($r * 2), ($r * 2))
    $g.DrawEllipse($ringPen, ($cx - $r), ($cy - $r), ($r * 2), ($r * 2))
    if ($isTach) {
        $rr = $r - 15
        $g.DrawArc($grnArc, ($cx - $rr), ($cy - $rr), ($rr * 2), ($rr * 2), 182, 82)
        $g.DrawArc($redArc, ($cx - $rr), ($cy - $rr), ($rr * 2), ($rr * 2), 342, 58)
    }
    $n = $labels.Length
    # Minor ticks
    $totMin = ($n - 1) * 4
    for ($k = 0; $k -le $totMin; $k++) {
        $deg = 138.0 + ($k / [float]$totMin) * 264.0
        $rad = $deg * [Math]::PI / 180.0
        $x1 = $cx + ($r - 10) * [Math]::Cos($rad); $y1 = $cy + ($r - 10) * [Math]::Sin($rad)
        $x2 = $cx + ($r - 20) * [Math]::Cos($rad); $y2 = $cy + ($r - 20) * [Math]::Sin($rad)
        $g.DrawLine($tickMin, $x1, $y1, $x2, $y2)
    }
    for ($i = 0; $i -lt $n; $i++) {
        $deg = 138.0 + ($i / [float]($n - 1)) * 264.0
        $rad = $deg * [Math]::PI / 180.0
        $x1 = $cx + ($r - 10) * [Math]::Cos($rad); $y1 = $cy + ($r - 10) * [Math]::Sin($rad)
        $x2 = $cx + ($r - 28) * [Math]::Cos($rad); $y2 = $cy + ($r - 28) * [Math]::Sin($rad)
        $g.DrawLine($tickMaj, $x1, $y1, $x2, $y2)
        $tx = $cx + ($r - 46) * [Math]::Cos($rad); $ty = $cy + ($r - 46) * [Math]::Sin($rad)
        $g.DrawString($labels[$i], $fDial, $wBr, $tx, $ty, $sfC)
    }
    $g.DrawString($unit, $fSub, $wBr, $cx, ($cy + $r * 0.44), $sfC)
    $nrad = $needleDeg * [Math]::PI / 180.0
    $g.DrawLine($redPen, $cx, $cy, ($cx + ($r - 22) * [Math]::Cos($nrad)), ($cy + ($r - 22) * [Math]::Sin($nrad)))
    $g.FillEllipse($hubBr, ($cx - 14), ($cy - 14), 28, 28)
}

function Draw-MiniDial($g, [float]$cx, [float]$cy, [float]$r, [string]$lbl, [float]$needleDeg, [bool]$warnLeft) {
    $g.FillEllipse($dialBr, ($cx - $r), ($cy - $r), ($r * 2), ($r * 2))
    $g.DrawEllipse($subPen, ($cx - $r), ($cy - $r), ($r * 2), ($r * 2))
    $rr = $r - 9
    if ($warnLeft) { $g.DrawArc($redArc, ($cx - $rr), ($cy - $rr), ($rr * 2), ($rr * 2), 145, 55) }
    else           { $g.DrawArc($redArc, ($cx - $rr), ($cy - $rr), ($rr * 2), ($rr * 2), 340, 55) }
    for ($k = 0; $k -le 4; $k++) {
        $deg = 150.0 + $k * 60.0
        $rad = $deg * [Math]::PI / 180.0
        $g.DrawLine($tickMin, ($cx + ($r - 6)*[Math]::Cos($rad)), ($cy + ($r - 6)*[Math]::Sin($rad)),
                              ($cx + ($r - 15)*[Math]::Cos($rad)), ($cy + ($r - 15)*[Math]::Sin($rad)))
    }
    $g.DrawString($lbl, $fMini, $wBr, $cx, ($cy + 24), $sfC)
    $nrad = $needleDeg * [Math]::PI / 180.0
    $g.DrawLine($redThin, $cx, $cy, ($cx + ($r - 13) * [Math]::Cos($nrad)), ($cy + ($r - 13) * [Math]::Sin($nrad)))
    $g.FillEllipse($hubBr, ($cx - 7), ($cy - 7), 14, 14)
}

# Left: Large Tachometer + 2 lower Air Pressure 1 & 2 mini dials
Draw-MainDial $g 206 176 144 @("0","5","10","15","20","25","30") "x100 RPM" 196 $true
Draw-MiniDial $g  92 360  54 "AIR 1" 295 $true
Draw-MiniDial $g 226 360  54 "AIR 2" 302 $true

# Right: Large Speedometer + 2 lower Fuel & Temp mini dials
Draw-MainDial $g 818 176 144 @("0","20","40","60","80","100","120") "km/h" 142 $false
Draw-MiniDial $g 798 360  54 "FUEL"  315 $true
Draw-MiniDial $g 932 360  54 "TEMP"  262 $false

# Center Wide Dark Rectangular TFT LCD (x=378..646, y=56..330) + 6 round warning LEDs below
$tftBg  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(10, 26, 48))
$tftHdr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(0, 118, 148))
$grnBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(30, 238, 110))
$ambBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 185, 22))
$redBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(238, 38, 38))
$bluBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(40, 145, 255))

$g.FillRectangle($tftBg, 378, 56, 268, 274)
$g.DrawRectangle($ringPen, 378, 56, 268, 274)
$g.FillRectangle($tftHdr, 381, 59, 262, 40)

$fTftHdr = New-Object System.Drawing.Font("Segoe UI", 20, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fTftBig = New-Object System.Drawing.Font("Consolas", 56, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fTftMed = New-Object System.Drawing.Font("Consolas", 25, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$g.DrawString("AMMAN BRT  |  ROUTE 99", $fTftHdr, $wBr, (New-Object System.Drawing.RectangleF(381, 61, 262, 36)), $sfC)
$g.DrawString("D", $fTftBig, $grnBr, (New-Object System.Drawing.RectangleF(394, 110, 74, 70)), $sfC)
$g.DrawString("0 km/h", $fTftMed, $wBr, (New-Object System.Drawing.RectangleF(472, 124, 160, 44)), $sfR)
$g.DrawString("AIR  8.5 bar", $fTftMed, $wBr, (New-Object System.Drawing.RectangleF(392, 198, 240, 36)), $sfC)
$g.DrawString("ODO  048210 km", $fTftHdr, $wBr, (New-Object System.Drawing.RectangleF(392, 248, 240, 34)), $sfC)
$g.DrawString("DOOR 1: CLSD   DOOR 2: CLSD", $fMini, $grnBr, (New-Object System.Drawing.RectangleF(386, 288, 252, 30)), $sfC)

# 6 small round warning indicator LEDs underneath TFT (y=362)
$indCols = @($grnBr, $grnBr, $ambBr, $redBr, $bluBr, $ambBr)
for ($i = 0; $i -lt 6; $i++) {
    $ix = 398 + $i * 42
    $g.FillEllipse($indCols[$i], $ix, 354, 24, 24)
    $g.DrawEllipse($subPen, $ix, 354, 24, 24)
}
$ringPen.Dispose(); $subPen.Dispose(); $tickMaj.Dispose(); $tickMin.Dispose(); $redPen.Dispose(); $redThin.Dispose()
$grnArc.Dispose(); $redArc.Dispose(); $dialBr.Dispose(); $hubBr.Dispose()
$tftBg.Dispose(); $tftHdr.Dispose(); $grnBr.Dispose(); $ambBr.Dispose(); $redBr.Dispose(); $bluBr.Dispose()
$fDial.Dispose(); $fSub.Dispose(); $fMini.Dispose(); $fTftHdr.Dispose(); $fTftBig.Dispose(); $fTftMed.Dispose()
Save-Png $bmp $g "cockpit_gauge_cluster.png"

# ==============================================================================
# 2. cockpit_radio_din.png (512 x 160) — Matte-Black 1-DIN Radio/Media Player
# ==============================================================================
$bmp, $g = New-Img24 512 160 ([System.Drawing.Color]::FromArgb(18, 20, 24))
$bezelP = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(65, 70, 78), 4)
$lcdBg  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(152, 178, 152))
$lcdTxt = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(18, 28, 20))
$btnBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(36, 40, 46))
$fRad   = New-Object System.Drawing.Font("Consolas", 30, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fBtn   = New-Object System.Drawing.Font("Arial", 16, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$g.DrawRectangle($bezelP, 6, 6, 500, 148)
# Left volume rotary knob
$g.FillEllipse($btnBr, 24, 34, 76, 76); $g.DrawEllipse($bezelP, 24, 34, 76, 76)
$g.DrawString("VOL", $fBtn, $wBr, (New-Object System.Drawing.RectangleF(24, 114, 76, 26)), $sfC)
# Center pale-green backlit LCD
$g.FillRectangle($lcdBg, 118, 22, 276, 70)
$g.DrawString("FM 99.7 AMMAN", $fRad, $lcdTxt, (New-Object System.Drawing.RectangleF(122, 26, 268, 62)), $sfC)
# Preset buttons under LCD
for ($i = 0; $i -lt 6; $i++) {
    $bx = 118 + $i * 47
    $g.FillRectangle($btnBr, $bx, 106, 40, 32)
    $g.DrawString([string]($i + 1), $fBtn, $wBr, (New-Object System.Drawing.RectangleF($bx, 106, 40, 32)), $sfC)
}
# Right USB / AUX / PWR buttons
$g.FillRectangle($btnBr, 412, 26, 78, 46); $g.DrawString("USB/BT", $fBtn, $wBr, (New-Object System.Drawing.RectangleF(412, 26, 78, 46)), $sfC)
$g.FillRectangle($btnBr, 412, 86, 78, 46); $g.DrawString("PA MIC", $fBtn, $wBr, (New-Object System.Drawing.RectangleF(412, 86, 78, 46)), $sfC)
$bezelP.Dispose(); $lcdBg.Dispose(); $lcdTxt.Dispose(); $btnBr.Dispose(); $fRad.Dispose(); $fBtn.Dispose()
Save-Png $bmp $g "cockpit_radio_din.png"

# ==============================================================================
# 3. cockpit_left_hvac.png (512 x 160) — Digital HVAC Controller (image_de3d36.jpg)
# ==============================================================================
$bmp, $g = New-Img24 512 160 ([System.Drawing.Color]::FromArgb(20, 22, 26))
$bezelP = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(72, 76, 84), 4)
$lcdBg  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(166, 186, 174))
$lcdTxt = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(16, 24, 20))
$btnBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(38, 42, 48))
$ledGrn = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(40, 235, 110))
$fHv    = New-Object System.Drawing.Font("Consolas", 34, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fBtn   = New-Object System.Drawing.Font("Arial", 16, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$g.DrawRectangle($bezelP, 6, 6, 500, 148)
# Left tactile buttons (FAN+, FAN-, AC)
foreach ($b in @(@(22,22,"AC"),@(22,64,"FAN+"),@(22,106,"FAN-"),@(88,22,"AUTO"),@(88,64,"FRESH"),@(88,106,"DEF"))) {
    $g.FillRectangle($btnBr, $b[0], $b[1], 56, 34)
    $g.DrawString($b[2], $fBtn, $wBr, (New-Object System.Drawing.RectangleF($b[0], $b[1], 56, 34)), $sfC)
}
# Center pale-gray/green LCD + 3 bottom LED bars
$g.FillRectangle($lcdBg, 160, 22, 192, 86)
$g.DrawString("22.0°C", $fHv, $lcdTxt, (New-Object System.Drawing.RectangleF(164, 24, 184, 52)), $sfC)
$g.DrawString("AUTO  |  COOL", $fBtn, $lcdTxt, (New-Object System.Drawing.RectangleF(164, 74, 184, 30)), $sfC)
for ($i = 0; $i -lt 3; $i++) { $g.FillRectangle($ledGrn, (186 + $i * 54), 122, 36, 12) }
# Right tactile buttons (TEMP+, TEMP-, PWR)
foreach ($b in @(@(368,22,"TEMP+"),@(368,64,"TEMP-"),@(368,106,"MODE"),@(434,22,"PWR"),@(434,64,"REAR"),@(434,106,"HEAT"))) {
    $g.FillRectangle($btnBr, $b[0], $b[1], 58, 34)
    $g.DrawString($b[2], $fBtn, $wBr, (New-Object System.Drawing.RectangleF($b[0], $b[1], 58, 34)), $sfC)
}
$bezelP.Dispose(); $lcdBg.Dispose(); $lcdTxt.Dispose(); $btnBr.Dispose(); $ledGrn.Dispose(); $fHv.Dispose(); $fBtn.Dispose()
Save-Png $bmp $g "cockpit_left_hvac.png"

# ==============================================================================
# 4. cockpit_cctv_screen.png (512 x 320) — 4-Quadrant Bus CCTV Monitor
# ==============================================================================
$bmp, $g = New-Img24 512 320 ([System.Drawing.Color]::FromArgb(12, 15, 20))
$camBg = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(24, 30, 38))
$gridP = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(88, 102, 118), 4)
$fCam  = New-Object System.Drawing.Font("Consolas", 17, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$camLabels = @("CAM 1 FRONT DOOR","CAM 2 MID DOOR","CAM 3 CABIN","CAM 4 REVERSE")
for ($i = 0; $i -lt 4; $i++) {
    $qx = ($i % 2) * 256; $qy = [Math]::Floor($i / 2) * 160
    $g.FillRectangle($camBg, ($qx + 6), ($qy + 6), 244, 148)
    $g.DrawRectangle($gridP, ($qx + 6), ($qy + 6), 244, 148)
    $g.DrawString($camLabels[$i], $fCam, $wBr, (New-Object System.Drawing.RectangleF(($qx + 14), ($qy + 12), 230, 26)), $sfL)
    $g.DrawString("14:06:22 REC", $fCam, [System.Drawing.Brushes]::LimeGreen, (New-Object System.Drawing.RectangleF(($qx + 14), ($qy + 124), 230, 24)), $sfR)
}
$camBg.Dispose(); $gridP.Dispose(); $fCam.Dispose()
Save-Png $bmp $g "cockpit_cctv_screen.png"

# ==============================================================================
# 5. cockpit_right_monitor.png (512 x 320) — Kentkart Driver MDT Touchscreen
# ==============================================================================
$bmp, $g = New-Img24 512 320 ([System.Drawing.Color]::FromArgb(14, 24, 38))
$tealB = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(0, 124, 146))
$okB   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(24, 182, 78))
$barB  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(22, 28, 38))
$icoB  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(72, 86, 104))
$fM1   = New-Object System.Drawing.Font("Segoe UI", 24, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fM2   = New-Object System.Drawing.Font("Segoe UI", 34, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fM3   = New-Object System.Drawing.Font("Consolas", 38, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$g.FillRectangle($tealB, 0, 0, 512, 54)
$g.DrawString("Route 99  Sweileh - Jordan Museum", $fM1, $wBr, (New-Object System.Drawing.RectangleF(12, 6, 488, 42)), $sfC)
$g.DrawString("NEXT: Sports City", $fM2, $wBr, (New-Object System.Drawing.RectangleF(14, 68, 484, 48)), $sfC)
$g.DrawString("14:06    00:00", $fM3, $wBr, (New-Object System.Drawing.RectangleF(14, 124, 484, 50)), $sfC)
$g.FillRectangle($okB, 146, 188, 220, 52)
$g.DrawString("ON TIME", $fM1, $wBr, (New-Object System.Drawing.RectangleF(146, 192, 220, 44)), $sfC)
# 5 bottom bezel icons
$g.FillRectangle($barB, 0, 266, 512, 54)
for ($i = 0; $i -lt 5; $i++) { $g.FillRectangle($icoB, (46 + $i * 92), 278, 52, 30) }
$tealB.Dispose(); $okB.Dispose(); $barB.Dispose(); $icoB.Dispose(); $fM1.Dispose(); $fM2.Dispose(); $fM3.Dispose()
Save-Png $bmp $g "cockpit_right_monitor.png"

$sfC.Dispose(); $sfL.Dispose(); $sfR.Dispose()
Write-Host "ALL M2.3b HERO COCKPIT TEXTURES GENERATED!"
