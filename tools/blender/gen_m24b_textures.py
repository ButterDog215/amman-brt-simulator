"""Generate M2.4b Cold & Dark front header textures (unlit STOP lens, unlit clock, 33|32|2 capacity without 90).

Outputs (ALL Emission = 0.0):
  - assets/textures/cabin/overhead_stop_sign_off.png    (512 x 160)
  - assets/textures/cabin/header_passenger_capacity.png (1024 x 256 RGBA)
  - assets/textures/cabin/header_clock_off.png          (512 x 220)
"""

import os
import subprocess
import tempfile

CABIN_DIR = r"C:\BRT Project\assets\textures\cabin"
OUT_STOP  = os.path.join(CABIN_DIR, "overhead_stop_sign_off.png")
OUT_CAP   = os.path.join(CABIN_DIR, "header_passenger_capacity.png")
OUT_CLOCK = os.path.join(CABIN_DIR, "header_clock_off.png")

PS_SCRIPT = r'''
param(
    [string]$OutStop,
    [string]$OutCap,
    [string]$OutClock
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

# ==============================================================================
# 1. OVERHEAD STOP SIGN — POWERED OFF DARK SMOKED-RED LENS (512 x 160)
# ==============================================================================
Ensure-Dir $OutStop
$c = New-Canvas 512 160; $bmp = $c[0]; $g = $c[1]
$g.Clear([System.Drawing.Color]::FromArgb(255, 36, 8, 8))  # #240808 deep smoked dark crimson
# Subtle dark inner bezel shadow
$pEdge = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 18, 4, 4), 12.0)
$g.DrawRectangle($pEdge, 6, 6, 500, 148)
$pEdge.Dispose()
# Faint unlit dark-burgundy STOP lettering (#421212, visible only up close — ZERO bright glow!)
$fStop = New-Object System.Drawing.Font("Segoe UI", 86, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$brStop = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 66, 18, 18))
$g.DrawString("STOP", $fStop, $brStop, [float]256.0, [float]82.0, $sfC)
$fStop.Dispose(); $brStop.Dispose()
$bmp.Save($OutStop, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ==============================================================================
# 2. HEADER PASSENGER CAPACITY (33 | 32 | 2 + NO SMOKING, NO 90!) (1024 x 256)
# ==============================================================================
Ensure-Dir $OutCap
$c = New-Canvas 1024 256; $bmp = $c[0]; $g = $c[1]

$colWhite = [System.Drawing.Color]::FromArgb(255, 246, 248, 250)
$colBlack = [System.Drawing.Color]::FromArgb(255, 18, 20, 24)
$colRed   = [System.Drawing.Color]::FromArgb(255, 188, 24, 28)
$brWhite  = New-Object System.Drawing.SolidBrush($colWhite)
$brBlack  = New-Object System.Drawing.SolidBrush($colBlack)
$pBlack   = New-Object System.Drawing.Pen($colBlack, 7.0)
$pBlackThin = New-Object System.Drawing.Pen($colBlack, 9.0)
$pBlackThin.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$pBlackThin.EndCap   = [System.Drawing.Drawing2D.LineCap]::Round

# Main white rounded capacity placard (left 730 px: 3 crisp compartments 33 | 32 | 2)
$rpCap = RoundedRectPath 12 16 716 224 18
$g.FillPath($brWhite, $rpCap)
$g.DrawPath($pBlack, $rpCap)
$rpCap.Dispose()

# Vertical divider lines separating 33 | 32 | 2
$g.DrawLine($pBlack, 252, 24, 252, 232)
$g.DrawLine($pBlack, 492, 24, 492, 232)

# Icon 1 (Seated passenger above "33", cx = 132)
$g.FillEllipse($brBlack, 118, 34, 24, 24)
$g.DrawLine($pBlackThin, 128, 62, 128, 102)
$g.DrawLine($pBlackThin, 128, 102, 158, 102)
$g.DrawLine($pBlackThin, 158, 102, 158, 126)
$g.DrawLine($pBlackThin, 114, 72, 114, 114)
$g.DrawLine($pBlackThin, 114, 114, 152, 114)

# Icon 2 (Standing passenger above "32", cx = 372)
$g.FillEllipse($brBlack, 360, 34, 24, 24)
$g.DrawLine($pBlackThin, 372, 62, 372, 102)
$g.DrawLine($pBlackThin, 354, 74, 390, 74)
$g.DrawLine($pBlackThin, 372, 102, 360, 128)
$g.DrawLine($pBlackThin, 372, 102, 384, 128)

# Icon 3 (Wheelchair user above "2", cx = 610)
$g.FillEllipse($brBlack, 598, 34, 22, 22)
$g.DrawLine($pBlackThin, 608, 58, 608, 94)
$g.DrawLine($pBlackThin, 608, 94, 636, 94)
$g.DrawLine($pBlackThin, 636, 94, 646, 122)
$g.DrawArc($pBlackThin, 578, 82, 48, 48, 30.0, 260.0)

# Bold crisp numbers: 33 | 32 | 2
$fNum = New-Object System.Drawing.Font("Segoe UI", 86, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$g.DrawString("33", $fNum, $brBlack, [float]132.0, [float]184.0, $sfC)
$g.DrawString("32", $fNum, $brBlack, [float]372.0, [float]184.0, $sfC)
$g.DrawString("2",  $fNum, $brBlack, [float]610.0, [float]184.0, $sfC)
$fNum.Dispose()

# Compact circular No-Smoking sticker on right side (cx = 886, cy = 128, r = 104)
$g.FillEllipse($brWhite, 782, 24, 208, 208)
# Cigarette icon inside
$g.FillRectangle($brBlack, 826, 124, 102, 20)
$g.FillRectangle($brWhite, 906, 124, 7, 20)
$pSmoke = New-Object System.Drawing.Pen($colBlack, 6.5)
$g.DrawArc($pSmoke, 916, 82, 24, 38, 210, 140)
$pSmoke.Dispose()
# Red prohibition ring & slash
$pRed = New-Object System.Drawing.Pen($colRed, 19.0)
$g.DrawEllipse($pRed, 794, 36, 184, 184)
$g.DrawLine($pRed, 822, 64, 950, 192)
$pRed.Dispose()

$brWhite.Dispose(); $brBlack.Dispose(); $pBlack.Dispose(); $pBlackThin.Dispose()
$bmp.Save($OutCap, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ==============================================================================
# 3. HEADER DIGITAL CLOCK — POWERED OFF SMOKED-BLACK LENS (512 x 220)
# ==============================================================================
Ensure-Dir $OutClock
$c = New-Canvas 512 220; $bmp = $c[0]; $g = $c[1]
$g.Clear([System.Drawing.Color]::FromArgb(255, 16, 18, 21))  # #101215 powered-off dark glass
$pClk = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 28, 31, 36), 8.0)
$g.DrawRectangle($pClk, 4, 4, 504, 212)
$pClk.Dispose()
# Ultra-subtle unlit 7-segment ghost (#191D22 — ZERO red/green glow, SurfaceGui ready!)
$fClk = New-Object System.Drawing.Font("Consolas", 112, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$brGhost = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 25, 29, 34))
$g.DrawString("88:88", $fClk, $brGhost, [float]256.0, [float]114.0, $sfC)
$fClk.Dispose(); $brGhost.Dispose()
$bmp.Save($OutClock, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

$sfC.Dispose()
Write-Output "Generated all 3 M2.4b Cold & Dark header textures OK"
'''


def main():
    fd, ps1 = tempfile.mkstemp(suffix=".ps1")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(PS_SCRIPT)
        res = subprocess.run(
            [
                "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1,
                "-OutStop", OUT_STOP,
                "-OutCap", OUT_CAP,
                "-OutClock", OUT_CLOCK,
            ],
            capture_output=True, text=True, check=True,
        )
        print(res.stdout.strip())
        if res.stderr.strip():
            raise RuntimeError("PowerShell stderr:\n" + res.stderr.strip())
    finally:
        if os.path.exists(ps1):
            os.remove(ps1)
    for p in (OUT_STOP, OUT_CAP, OUT_CLOCK):
        assert os.path.exists(p) and os.path.getsize(p) > 1500, f"Missing/empty texture: {p}"
        print(f"  {os.path.basename(p):32s} -> {os.path.getsize(p):7d} bytes")


if __name__ == "__main__":
    main()
