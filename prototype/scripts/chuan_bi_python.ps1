# Chuan bi Python 3.12 di dong (embeddable) trong prototype\python va cai thu vien.
# Chay MOT LAN tren may phat trien co Internet:
#   powershell -ExecutionPolicy Bypass -File scripts\chuan_bi_python.ps1 [-Dev]
# -Dev: cai them thu vien kiem thu (requirements-dev.txt).
# Ghi chu: file nay co y chi dung ky tu ASCII (PowerShell 5.1 doc file khong BOM theo ANSI).
param([switch]$Dev)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$goc = Split-Path -Parent $PSScriptRoot
$py = Join-Path $goc "python"
$phienBan = "3.12.10"

if (-not (Test-Path (Join-Path $py "python.exe"))) {
    New-Item -ItemType Directory -Force $py | Out-Null
    $zip = Join-Path $env:TEMP "python-$phienBan-embed-amd64.zip"
    Write-Host "Dang tai Python $phienBan embeddable..."
    Invoke-WebRequest "https://www.python.org/ftp/python/$phienBan/python-$phienBan-embed-amd64.zip" -OutFile $zip
    Expand-Archive $zip -DestinationPath $py -Force
    # Bat site-packages va cho phep import thu muc ung_dung (thu muc cha).
    $pth = Get-ChildItem $py -Filter "python*._pth" | Select-Object -First 1
    Set-Content -Path $pth.FullName -Encoding ascii -Value @(
        ($pth.BaseName + ".zip"), ".", "..", "Lib\site-packages", "import site")
    Write-Host "Dang cai pip..."
    $getPip = Join-Path $env:TEMP "get-pip.py"
    Invoke-WebRequest "https://bootstrap.pypa.io/get-pip.py" -OutFile $getPip
    & (Join-Path $py "python.exe") $getPip --no-warn-script-location
}

$pyExe = Join-Path $py "python.exe"
& $pyExe -m pip install --no-warn-script-location -r (Join-Path $goc "requirements.txt")
if ($Dev) {
    & $pyExe -m pip install --no-warn-script-location -r (Join-Path $goc "requirements-dev.txt")
}
Write-Host "Xong. Python di dong: $pyExe"
