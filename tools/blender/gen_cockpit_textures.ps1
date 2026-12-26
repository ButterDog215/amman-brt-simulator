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

$wBr   = [System.Drawing.Brushes]::White
$sfC   = Make-SF ([System.Drawing.StringAlignment]::Center)
$sfL   = Make-SF ([System.Drawing.StringAlignment]::Near)
$sfR   = Make-SF ([System.Drawing.StringAlignment]::Far)

# ==============================================================================
# 1. cockpit_gauge_cluster.png (1024 x 440) — Authentic King Long Instrument Cluster
# ==============================================================================
$bmp, $g = New-Img24 1024 440 ([System.Drawing.Color]::FromArgb(18, 20, 24))

$ringPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(170, 178, 186), 5)
$tickPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(230, 234, 240), 3)
$redPen  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(235, 32, 32), 6)
$redPen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$redPen.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
$grnPen  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(26, 205, 86), 9)
$redArc  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(225, 34, 34), 9)
$dialBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(10, 12, 16))
$hubBr   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(52, 56, 62))
$fDial   = New-Object System.Drawing.Font("Arial", 22, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fSub    = New-Object System.Drawing.Font("Arial", 16, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

function Draw-Dial($g, [float]$cx, [float]$cy, [float]$r, [string[]]$labels, [string]$unit, [float]$needleDeg, [bool]$ecoBand) {
    $g.FillEllipse($dialBr, ($cx - $r), ($cy - $r), ($r * 2), ($r * 2))
    $g.DrawEllipse($ringPen, ($cx - $r), ($cy - $r), ($r * 2), ($r * 2))
    if ($ecoBand) {
        $rr = $r - 16
        $g.DrawArc($grnPen, ($cx - $rr), ($cy - $rr), ($rr * 2), ($rr * 2), 185, 85)
        $g.DrawArc($redArc, ($cx - $rr), ($cy - $rr), ($rr * 2), ($rr * 2), 340, 55)
    }
    $n = $labels.Length
    for ($i = 0; $i -lt $n; $i++) {
        $deg = 135.0 + ($i / [float]($n - 1)) * 270.0
        $rad = $deg * [Math]::PI / 180.0
        $x1 = $cx + ($r - 12) * [Math]::Cos($rad); $y1 = $cy + ($r - 12) * [Math]::Sin($rad)
        $x2 = $cx + ($r - 28) * [Math]::Cos($rad); $y2 = $cy + ($r - 28) * [Math]::Sin($rad)
        $g.DrawLine($tickPen, $x1, $y1, $x2, $y2)
        $tx = $cx + ($r - 48) * [Math]::Cos($rad); $ty = $cy + ($r - 48) * [Math]::Sin($rad)
        $g.DrawString($labels[$i], $fDial, $wBr, $tx, $ty, $sfC)
    }
    $g.DrawString($unit, $fSub, $wBr, $cx, ($cy + $r * 0.42), $sfC)
    $nrad = $needleDeg * [Math]::PI / 180.0
    $g.DrawLine($redPen, $cx, $cy, ($cx + ($r - 24) * [Math]::Cos($nrad)), ($cy + ($r - 24) * [Math]::Sin($nrad)))
    $g.FillEllipse($hubBr, ($cx - 14), ($cy - 14), 28, 28)
}

# Left Large Speedometer (0-120 km/h) & Right Large Tachometer (0-30 x100 RPM)
Draw-Dial $g 218 205 152 @("0","20","40","60","80","100","120") "km/h" 142 $false
Draw-Dial $g 806 205 152 @("0","5","10","15","20","25","30")   "x100 RPM" 195 $true

# 4 Mini Gauges (Air 1, Air 2, Fuel, Temp)
foreach ($mg in @(
    @(68,  345, "AIR 1", 290),
    @(68,  105, "TEMP",  260),
    @(956, 345, "AIR 2", 295),
    @(956, 105, "FUEL",  310)
)) {
    $mx = [float]$mg[0]; $my = [float]$mg[1]; $mr = 52.0
    $g.FillEllipse($dialBr, ($mx - $mr), ($my - $mr), ($mr * 2), ($mr * 2))
    $g.DrawEllipse($ringPen, ($mx - $mr), ($my - $mr), ($mr * 2), ($mr * 2))
    $g.DrawString($mg[2], $fSub, $wBr, $mx, ($my + 26), $sfC)
    $mrad = ([float]$mg[3]) * [Math]::PI / 180.0
    $g.DrawLine($redPen, $mx, $my, ($mx + 34 * [Math]::Cos($mrad)), ($my + 34 * [Math]::Sin($mrad)))
}

# Center Rectangular TFT LCD Multi-Info Screen (x=392..632, y=72..342)
$tftBg  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(10, 28, 52))
$tftHdr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(0, 118, 148))
$grnBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(30, 235, 110))
$ambBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 185, 20))
$redBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(235, 42, 42))

$g.FillRectangle($tftBg, 392, 72, 240, 270)
$g.DrawRectangle($ringPen, 392, 72, 240, 270)
$g.FillRectangle($tftHdr, 395, 75, 234, 38)

$fTftHdr = New-Object System.Drawing.Font("Segoe UI", 20, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fTftBig = New-Object System.Drawing.Font("Consolas", 52, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fTftMed = New-Object System.Drawing.Font("Consolas", 24, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$g.DrawString("AMMAN BRT  |  R99", $fTftHdr, $wBr, (New-Object System.Drawing.RectangleF(395, 76, 234, 36)), $sfC)
$g.DrawString("D", $fTftBig, $grnBr, (New-Object System.Drawing.RectangleF(406, 122, 68, 64)), $sfC)
$g.DrawString("0 km/h", $fTftMed, $wBr, (New-Object System.Drawing.RectangleF(476, 132, 146, 44)), $sfR)
$g.DrawString("AIR  8.5 bar", $fTftMed, $wBr, (New-Object System.Drawing.RectangleF(406, 198, 212, 34)), $sfC)
$g.DrawString("ODO 048210 km", $fTftHdr, $wBr, (New-Object System.Drawing.RectangleF(406, 244, 212, 30)), $sfC)

# 6 small indicator icons along bottom of TFT
$indCols = @($grnBr, $grnBr, $ambBr, $redBr, $grnBr, $ambBr)
for ($i = 0; $i -lt 6; $i++) {
    $g.FillEllipse($indCols[$i], (410 + $i * 36), 296, 22, 22)
}

$ringPen.Dispose(); $tickPen.Dispose(); $redPen.Dispose(); $grnPen.Dispose(); $redArc.Dispose()
$dialBr.Dispose(); $hubBr.Dispose(); $tftBg.Dispose(); $tftHdr.Dispose(); $grnBr.Dispose(); $ambBr.Dispose(); $redBr.Dispose()
$fDial.Dispose(); $fSub.Dispose(); $fTftHdr.Dispose(); $fTftBig.Dispose(); $fTftMed.Dispose()
Save-Png $bmp $g "cockpit_gauge_cluster.png"

# ==============================================================================
# 2. cockpit_zf_keypad.png (512 x 256) — ZF Ecolife Automatic Gearbox Keypad
# ==============================================================================
$bmp, $g = New-Img24 512 256 ([System.Drawing.Color]::FromArgb(20, 22, 26))
$btnBg   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(32, 36, 42))
$btnAct  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(14, 72, 34))
$grnTxt  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(40, 255, 115))
$grnPen  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(32, 215, 95), 4)
$fZF     = New-Object System.Drawing.Font("Arial Black", 48, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fZFLbl  = New-Object System.Drawing.Font("Arial", 20, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$g.DrawString("ZF ECOLIFE", $fZFLbl, $wBr, (New-Object System.Drawing.RectangleF(20, 14, 472, 34)), $sfC)
$keys = @("1","2","3","D","N","R")
for ($i = 0; $i -lt 6; $i++) {
    $kx = 18 + $i * 80
    $br = if ($keys[$i] -eq "N") { $btnAct } else { $btnBg }
    $g.FillRectangle($br, $kx, 68, 72, 136)
    $g.DrawRectangle($grnPen, $kx, 68, 72, 136)
    $g.DrawString($keys[$i], $fZF, $grnTxt, (New-Object System.Drawing.RectangleF($kx, 76, 72, 108)), $sfC)
    # Status LED pip
    if ($keys[$i] -eq "N") { $g.FillEllipse($grnTxt, ($kx + 28), 182, 16, 16) }
}
$btnBg.Dispose(); $btnAct.Dispose(); $grnTxt.Dispose(); $grnPen.Dispose(); $fZF.Dispose(); $fZFLbl.Dispose()
Save-Png $bmp $g "cockpit_zf_keypad.png"

# ==============================================================================
# 3. cockpit_rocker_panel.png (1024 x 512) — Dual Rows of Backlit Rocker Switches
# ==============================================================================
$bmp, $g = New-Img24 1024 512 ([System.Drawing.Color]::FromArgb(24, 26, 30))
$swBg  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(14, 15, 18))
$swRed = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(165, 18, 22))
$ambLt = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 165, 20))
$redLt = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 38, 38))
$swPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(72, 76, 84), 4)
$fSw   = New-Object System.Drawing.Font("Arial", 22, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$rows = @(
    @("LIGHT","FOG","CABIN","AC","WIPER","DEF","EXH","FAN"),
    @("HAZ","KNEEL","RAMP","STOP","D1","D2","EMERG","AUX")
)
for ($r = 0; $r -lt 2; $r++) {
    $ry = 28 + $r * 238
    for ($c = 0; $c -lt 8; $c++) {
        $rx = 20 + $c * 124
        $lbl = $rows[$r][$c]
        $isRed = ($lbl -in @("HAZ","D1","D2","EMERG"))
        $g.FillRectangle($(if ($isRed) { $swRed } else { $swBg }), $rx, $ry, 110, 208)
        $g.DrawRectangle($swPen, $rx, $ry, 110, 208)
        $g.FillRectangle($(if ($isRed) { $redLt } else { $ambLt }), ($rx + 26), ($ry + 18), 58, 16)
        $g.DrawString($lbl, $fSw, $wBr, (New-Object System.Drawing.RectangleF($rx, ($ry + 68), 110, 80)), $sfC)
    }
}
$swBg.Dispose(); $swRed.Dispose(); $ambLt.Dispose(); $redLt.Dispose(); $swPen.Dispose(); $fSw.Dispose()
Save-Png $bmp $g "cockpit_rocker_panel.png"

# ==============================================================================
# 4. cockpit_cctv_screen.png (512 x 320) — 4-Split Bus CCTV Monitor Feed
# ==============================================================================
$bmp, $g = New-Img24 512 320 ([System.Drawing.Color]::FromArgb(14, 18, 22))
$camBg = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(28, 34, 42))
$gridP = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(80, 95, 110), 4)
$fCam  = New-Object System.Drawing.Font("Consolas", 18, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$camLabels = @("CAM 1 FRONT DOOR","CAM 2 MID DOOR","CAM 3 CABIN AISLE","CAM 4 REAR REV")
for ($i = 0; $i -lt 4; $i++) {
    $qx = ($i % 2) * 256; $qy = [Math]::Floor($i / 2) * 160
    $g.FillRectangle($camBg, ($qx + 6), ($qy + 6), 244, 148)
    $g.DrawRectangle($gridP, ($qx + 6), ($qy + 6), 244, 148)
    $g.DrawString($camLabels[$i], $fCam, $wBr, (New-Object System.Drawing.RectangleF(($qx + 14), ($qy + 12), 230, 26)), $sfL)
    $g.DrawString("REC 14:06:22", $fCam, [System.Drawing.Brushes]::LimeGreen, (New-Object System.Drawing.RectangleF(($qx + 14), ($qy + 124), 230, 24)), $sfR)
}
$camBg.Dispose(); $gridP.Dispose(); $fCam.Dispose()
Save-Png $bmp $g "cockpit_cctv_screen.png"

# ==============================================================================
# 5. cockpit_right_monitor.png (512 x 320) — Kentkart Driver MDT Tablet
# ==============================================================================
$bmp, $g = New-Img24 512 320 ([System.Drawing.Color]::FromArgb(14, 24, 38))
$tealB = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(0, 128, 148))
$okB   = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(24, 178, 76))
$fM1   = New-Object System.Drawing.Font("Segoe UI", 28, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fM2   = New-Object System.Drawing.Font("Segoe UI", 36, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fM3   = New-Object System.Drawing.Font("Consolas", 46, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$g.FillRectangle($tealB, 0, 0, 512, 62)
$g.DrawString("KENTKART MDT   |   ROUTE 99", $fM1, $wBr, (New-Object System.Drawing.RectangleF(14, 8, 484, 46)), $sfC)
$g.DrawString("NEXT: Sports City", $fM2, $wBr, (New-Object System.Drawing.RectangleF(16, 84, 480, 54)), $sfC)
$g.DrawString("DELTA  00:00", $fM3, $wBr, (New-Object System.Drawing.RectangleF(16, 154, 480, 58)), $sfC)
$g.FillRectangle($okB, 146, 232, 220, 58)
$g.DrawString("ON TIME", $fM1, $wBr, (New-Object System.Drawing.RectangleF(146, 236, 220, 50)), $sfC)
$tealB.Dispose(); $okB.Dispose(); $fM1.Dispose(); $fM2.Dispose(); $fM3.Dispose()
Save-Png $bmp $g "cockpit_right_monitor.png"

$sfC.Dispose(); $sfL.Dispose(); $sfR.Dispose()
Write-Host "ALL M2.3 COCKPIT TEXTURES GENERATED!"
