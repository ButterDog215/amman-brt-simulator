Add-Type -AssemblyName System.Drawing

$outDir = "C:\BRT Project\assets\textures\interior"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function U($s) { return [System.Text.RegularExpressions.Regex]::Unescape($s) }

function New-Img32([int]$w, [int]$h, [System.Drawing.Color]$bg) {
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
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

function Make-SF([bool]$rtl, $align = [System.Drawing.StringAlignment]::Center) {
    $sf = New-Object System.Drawing.StringFormat
    if ($rtl) {
        $sf.FormatFlags = [System.Drawing.StringFormatFlags]::DirectionRightToLeft -bor [System.Drawing.StringFormatFlags]::NoWrap
    } else {
        $sf.FormatFlags = [System.Drawing.StringFormatFlags]::NoWrap
    }
    $sf.Alignment = $align
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    return $sf
}

$wBr = [System.Drawing.Brushes]::White

# ==============================================================================
# 1. kentkart_lcd_screen.png (1024 x 576) — Amman BRT Kentkart Overhead LCD
# ==============================================================================
$bmp, $g = New-Img32 1024 576 ([System.Drawing.Color]::FromArgb(255, 240, 244, 248))

# Top teal header bar (#00778B)
$tealBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 0, 119, 139))
$navyBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 11, 28, 44))
$pillBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 0, 165, 181))
$blueBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 18, 88, 165))
$darkBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 20, 24, 30))
$parkBr  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 185, 224, 178))

$g.FillRectangle($tealBr, 0, 0, 1024, 64)
# Left half dark-navy route spine
$g.FillRectangle($navyBr, 0, 64, 490, 412)
# Right half stylized Amman map (parks + pink/magenta BRT corridor + gray roads)
$g.FillRectangle($parkBr, 540, 120, 160, 110)
$g.FillRectangle($parkBr, 770, 260, 190, 140)
$roadPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 205, 212, 220), 6)
$brtPen  = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 196, 30, 86), 10)
$g.DrawLine($roadPen, 510, 160, 1010, 220)
$g.DrawLine($roadPen, 520, 340, 1000, 290)
$g.DrawLine($roadPen, 680, 70,  730,  470)
$g.DrawLine($roadPen, 840, 70,  890,  470)
$g.DrawBezier($brtPen, 525, 430, 650, 320, 780, 240, 960, 120)
$g.FillEllipse($pillBr, 745, 225, 24, 24)
$roadPen.Dispose(); $brtPen.Dispose()

# Speed badge top-right of map
$g.FillRectangle($navyBr, 855, 82, 150, 44)
$fHdr = New-Object System.Drawing.Font("Segoe UI", 26, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fStp = New-Object System.Drawing.Font("Segoe UI", 25, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fSml = New-Object System.Drawing.Font("Segoe UI", 22, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$sfL  = Make-SF $false ([System.Drawing.StringAlignment]::Near)
$sfC  = Make-SF $false ([System.Drawing.StringAlignment]::Center)
$sfR  = Make-SF $false ([System.Drawing.StringAlignment]::Far)

$g.DrawString("Amman Vision   |   BRT", $fHdr, $wBr, (New-Object System.Drawing.RectangleF(20, 10, 460, 44)), $sfL)
$g.DrawString("36°C     14:06     06.06.2024", $fHdr, $wBr, (New-Object System.Drawing.RectangleF(520, 10, 480, 44)), $sfR)
$g.DrawString("000 km/h", $fSml, $wBr, (New-Object System.Drawing.RectangleF(855, 82, 150, 44)), $sfC)

# Route spine & stops on left dark-navy half
$spinePen = New-Object System.Drawing.Pen([System.Drawing.Color]::White, 6)
$g.DrawLine($spinePen, 54, 110, 54, 420)
$spinePen.Dispose()
$stops = @(
    @("Sweileh Terminal",      120, $false),
    @("University of Jordan",  200, $false),
    @("Sports City Terminal",  285, $true),
    @("Tariq Station",         370, $false)
)
foreach ($st in $stops) {
    $sy = $st[1]
    if ($st[2]) {
        $g.FillRectangle($pillBr, 24, ($sy - 26), 444, 52)
    }
    $g.FillEllipse($wBr, 42, ($sy - 12), 24, 24)
    $g.DrawString($st[0], $fStp, $wBr, (New-Object System.Drawing.RectangleF(86, ($sy - 22), 380, 44)), $sfL)
}

# Bottom blue route bar + white Arabic ticker strip
$g.FillRectangle($blueBr, 0, 476, 1024, 52)
$g.FillRectangle($wBr, 0, 528, 1024, 48)
$g.DrawString("Route 99 :   Sweileh Terminal  -  Jordan Museum", $fHdr, $wBr, (New-Object System.Drawing.RectangleF(24, 480, 976, 44)), $sfC)
$AR_TICKER = U "\u0627\u0644\u0628\u0627\u0635 \u0633\u0631\u064a\u0639 \u0627\u0644\u062a\u0631\u062f\u062f  -  \u0645\u062d\u0637\u0629 \u0627\u0644\u0645\u062f\u064a\u0646\u0629 \u0627\u0644\u0631\u064a\u0627\u0636\u064a\u0629  -  \u0623\u0647\u0644\u0627\u064b \u0628\u0643\u0645"
$sfRtlC = Make-SF $true ([System.Drawing.StringAlignment]::Center)
$g.DrawString($AR_TICKER, $fSml, $darkBr, (New-Object System.Drawing.RectangleF(20, 530, 984, 44)), $sfRtlC)

$tealBr.Dispose(); $navyBr.Dispose(); $pillBr.Dispose(); $blueBr.Dispose(); $darkBr.Dispose(); $parkBr.Dispose()
$fHdr.Dispose(); $fStp.Dispose(); $fSml.Dispose()
Save-Png $bmp $g "kentkart_lcd_screen.png"

# ==============================================================================
# 2. validator_amman_vision.png (512 x 768) — Amman Vision (Kentkart) NFC Validator
# ==============================================================================
$bmp, $g = New-Img32 512 768 ([System.Drawing.Color]::FromArgb(255, 16, 18, 22))

# Upper blue LCD display area (y=28..370)
$hdrBlue = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 12, 84, 178))
$skyBlue = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 24, 146, 224))
$ledBlue = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 0, 90, 255))
$qrGray  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 42, 46, 54))

$g.FillRectangle($hdrBlue, 32, 28, 448, 64)
$g.FillRectangle($skyBlue, 32, 92, 448, 280)

$fVHdr = New-Object System.Drawing.Font("Segoe UI", 26, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fVEn  = New-Object System.Drawing.Font("Segoe UI", 28, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fVClk = New-Object System.Drawing.Font("Segoe UI", 86, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fVAr  = New-Object System.Drawing.Font("Segoe UI", 34, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

$g.DrawString("Amman Vision", $fVHdr, $wBr, (New-Object System.Drawing.RectangleF(46, 36, 240, 48)), $sfL)
$g.DrawString("25.12.2026",   $fVHdr, $wBr, (New-Object System.Drawing.RectangleF(286, 36, 180, 48)), $sfR)

$AR_ENJOY = U "\u0627\u0633\u062a\u0645\u062a\u0639 \u0628\u0627\u0644\u0631\u062d\u0644\u0629"
$AR_ADULT = U "\u0628\u0627\u0644\u063a"
$g.DrawString("Enjoy the ride", $fVEn,  $wBr, (New-Object System.Drawing.RectangleF(32, 106, 448, 42)), $sfC)
$g.DrawString($AR_ENJOY,        $fVAr,  $wBr, (New-Object System.Drawing.RectangleF(32, 148, 448, 50)), $sfRtlC)
$g.DrawString("18:55",          $fVClk, $wBr, (New-Object System.Drawing.RectangleF(32, 202, 448, 102)), $sfC)
$g.DrawString($AR_ADULT,        $fVAr,  $wBr, (New-Object System.Drawing.RectangleF(32, 310, 448, 52)), $sfRtlC)

# Lower dark bezel: QR scanner window + twin glowing vertical cobalt-blue LED bars + glowing blue NFC icon
$g.FillRectangle($qrGray, 176, 412, 160, 108)
$g.FillRectangle($ledBlue, 56,  426, 22, 190)
$g.FillRectangle($ledBlue, 434, 426, 22, 190)

# Circular glowing blue NFC contactless ring + waves at bottom center (256, 650)
$nfcPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 0, 115, 255), 10)
$g.DrawEllipse($nfcPen, 184, 578, 144, 144)
$wavePen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 80, 180, 255), 8)
$wavePen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$wavePen.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round
foreach ($rad in @(24, 42, 60)) {
    $g.DrawArc($wavePen, (242 - $rad), (650 - $rad), ($rad * 2), ($rad * 2), -42, 84)
}
$nfcPen.Dispose(); $wavePen.Dispose()
$hdrBlue.Dispose(); $skyBlue.Dispose(); $ledBlue.Dispose(); $qrGray.Dispose()
$fVHdr.Dispose(); $fVEn.Dispose(); $fVClk.Dispose(); $fVAr.Dispose()
Save-Png $bmp $g "validator_amman_vision.png"

# ==============================================================================
# 3. overhead_stop_sign.png (512 x 160) — Illuminated Red STOP Box Face
# ==============================================================================
$bmp, $g = New-Img32 512 160 ([System.Drawing.Color]::FromArgb(255, 62, 6, 8))
$redGlow = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 255, 34, 34))
$fStop = New-Object System.Drawing.Font("Arial Black", 104, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString("STOP", $fStop, $redGlow, (New-Object System.Drawing.RectangleF(0, 8, 512, 144)), $sfC)
$redGlow.Dispose(); $fStop.Dispose()
Save-Png $bmp $g "overhead_stop_sign.png"

# ==============================================================================
# 4. bulkhead_stickers.png (1024 x 256 RGBA) — 90 Speed, 33|32|2 Table, No-Smoke, 19:05 Clock
# ==============================================================================
$bmp, $g = New-Img32 1024 256 ([System.Drawing.Color]::Transparent)
$blkBr = [System.Drawing.Brushes]::Black
$redBr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 215, 20, 24))
$blkPen = New-Object System.Drawing.Pen([System.Drawing.Color]::Black, 10)
$redPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 215, 20, 24), 16)

# 1) White circular black-bordered "90" speed limit (x=28..228, y=28..228)
$g.FillEllipse($wBr, 28, 28, 200, 200)
$g.DrawEllipse($blkPen, 34, 34, 188, 188)
$f90 = New-Object System.Drawing.Font("Arial Black", 92, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString("90", $f90, $blkBr, (New-Object System.Drawing.RectangleF(28, 36, 200, 188)), $sfC)

# 2) Rectangular "33 | 32 | 2" capacity table (x=265..565, y=54..202)
$g.FillRectangle($wBr, 265, 54, 300, 148)
$g.DrawRectangle($blkPen, 265, 54, 300, 148)
$g.DrawLine($blkPen, 365, 54, 365, 202)
$g.DrawLine($blkPen, 465, 54, 465, 202)
$fCap = New-Object System.Drawing.Font("Arial Black", 48, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString("33", $fCap, $blkBr, (New-Object System.Drawing.RectangleF(265, 68, 100, 120)), $sfC)
$g.DrawString("32", $fCap, $blkBr, (New-Object System.Drawing.RectangleF(365, 68, 100, 120)), $sfC)
$g.DrawString("2",  $fCap, $blkBr, (New-Object System.Drawing.RectangleF(465, 68, 100, 120)), $sfC)

# 3) No-Smoking circle icon (x=600..756, y=50..206)
$g.FillEllipse($wBr, 600, 50, 156, 156)
$g.FillRectangle($blkBr, 632, 124, 92, 14)
$g.DrawEllipse($redPen, 608, 58, 140, 140)
$g.DrawLine($redPen, 628, 78, 728, 178)

# 4) Red "19:05" 4-digit LED clock on black bezel (x=786..1006, y=58..198)
$g.FillRectangle($blkBr, 786, 58, 220, 140)
$fClk = New-Object System.Drawing.Font("Consolas", 68, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString("19:05", $fClk, $redBr, (New-Object System.Drawing.RectangleF(786, 68, 220, 120)), $sfC)

$redBr.Dispose(); $blkPen.Dispose(); $redPen.Dispose(); $f90.Dispose(); $fCap.Dispose(); $fClk.Dispose()
Save-Png $bmp $g "bulkhead_stickers.png"

# ==============================================================================
# 5. fire_extinguisher_sign.png (512 x 256) — Bilingual Fire Extinguisher Placard
# ==============================================================================
$bmp, $g = New-Img32 512 256 ([System.Drawing.Color]::FromArgb(255, 238, 240, 242))
$redBr = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 205, 18, 22))
$blkPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 40, 44, 48), 6)
$g.DrawRectangle($blkPen, 8, 8, 496, 240)
# Stylized red fire extinguisher icon on left (x=36..130, y=38..218)
$g.FillRectangle($redBr, 52, 86, 58, 122)
$g.FillEllipse($redBr, 52, 66, 58, 40)
$g.FillRectangle($blkBr, 68, 46, 26, 22)
$g.FillRectangle($blkBr, 88, 52, 34, 10)
$g.FillRectangle($blkBr, 36, 74, 14, 72)

$AR_FIRE = U "\u0637\u0641\u0627\u064a\u0629 \u0627\u0644\u062d\u0631\u064a\u0642"
$fFAr = New-Object System.Drawing.Font("Segoe UI", 56, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fFEn = New-Object System.Drawing.Font("Arial", 32, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString($AR_FIRE, $fFAr, $blkBr, (New-Object System.Drawing.RectangleF(138, 34, 352, 104)), $sfRtlC)
$g.DrawString("FIRE EXTINGUISHER", $fFEn, $blkBr, (New-Object System.Drawing.RectangleF(138, 142, 352, 76)), $sfC)
$redBr.Dispose(); $blkPen.Dispose(); $fFAr.Dispose(); $fFEn.Dispose()
Save-Png $bmp $g "fire_extinguisher_sign.png"

# ==============================================================================
# 6. sunshade_kinglong.png (1024 x 256) — Matte-Charcoal Roller Blind w/ King Long Logo
# ==============================================================================
$bmp, $g = New-Img32 1024 256 ([System.Drawing.Color]::FromArgb(255, 26, 28, 31))
$shadeBg = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 26, 28, 31))
# Crisp white hollow King Long oval + swept wing on left (cx=170, cy=128, sc=95)
$cx = 170.0; $cy = 128.0; $sc = 94.0
$g.FillEllipse($wBr, ($cx - 1.00 * $sc), ($cy - 0.62 * $sc), (2.00 * $sc), (1.24 * $sc))
$g.FillEllipse($shadeBg, ($cx - 0.86 * $sc), ($cy - 0.49 * $sc), (1.72 * $sc), (0.98 * $sc))
$wingNorm = @(
    @(-0.24,  0.34), @( 0.18,  0.34), @(-0.10,  0.06), @( 0.20,  0.06),
    @( 0.34,  0.01), @( 0.76, -0.30), @( 0.42, -0.52), @(-0.14, -0.07),
    @(-0.30, -0.04), @(-0.68, -0.03), @(-0.46,  0.16)
)
$wPts = New-Object System.Collections.Generic.List[System.Drawing.PointF]
foreach ($p in $wingNorm) { $wPts.Add((New-Object System.Drawing.PointF(($cx + $p[0] * $sc), ($cy - $p[1] * $sc)))) }
$g.FillPolygon($wBr, $wPts.ToArray())

# Slanted KING LONG + www.king-long.com on right
$fKL  = New-Object System.Drawing.Font("Arial Black", 86, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fUrl = New-Object System.Drawing.Font("Arial", 30, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$st = $g.Save()
$m = New-Object System.Drawing.Drawing2D.Matrix
$m.Translate(310.0, 56.0); $m.Shear(-0.16, 0.0)
$g.Transform = $m
$g.DrawString("KING LONG", $fKL, $wBr, (New-Object System.Drawing.RectangleF(0, 0, 680, 110)), $sfL)
$g.Restore($st); $m.Dispose()
$g.DrawString("www.king-long.com", $fUrl, $wBr, (New-Object System.Drawing.RectangleF(320, 174, 620, 52)), $sfL)

$shadeBg.Dispose(); $fKL.Dispose(); $fUrl.Dispose()
$sfL.Dispose(); $sfC.Dispose(); $sfR.Dispose(); $sfRtlC.Dispose()
Save-Png $bmp $g "sunshade_kinglong.png"

Write-Host "ALL PASS 4 INTERIOR PROP TEXTURES GENERATED!"
