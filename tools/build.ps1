param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

$Assets = Join-Path $ProjectRoot "assets"
$Icon = Join-Path $ProjectRoot "assets\firefly.ico"
$VersionFile = Join-Path $ProjectRoot "tools\version_info.txt"

& $Python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "FireflyPet" `
    --icon $Icon `
    --add-data "$Assets;assets" `
    --version-file $VersionFile `
    --distpath "dist" `
    --workpath "build" `
    --specpath "build" `
    "firefly_pet.py"

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller 构建失败，退出码 $LASTEXITCODE"
}

$BuiltExe = Join-Path $ProjectRoot "dist\FireflyPet.exe"
$FinalExe = Join-Path $ProjectRoot "dist\流萤桌宠.exe"
if (Test-Path -LiteralPath $BuiltExe) {
    Move-Item -LiteralPath $BuiltExe -Destination $FinalExe -Force
}
if (-not (Test-Path -LiteralPath $FinalExe)) {
    throw "未找到构建结果: $FinalExe"
}

# Some classroom/agent workspaces are low-integrity directories.  Raising the
# launched executable's integrity level lets its one-file temp extraction and
# AppData state work when the user double-clicks from such a folder.
try {
    & icacls $FinalExe /setintegritylevel Medium 1>$null
} catch {
    # not fatal outside Windows or on a profile without permission
}

Write-Host ""
Write-Host "构建完成: $FinalExe"
exit 0
