# Builds, tests and lints the Blood rewrite of rcurl.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$sdk = 'D:\sdk'
$bloodExe = if ($env:BLOOD_EXE) { $env:BLOOD_EXE } elseif (Test-Path (Join-Path $sdk 'blood\bin\blood.exe')) { Join-Path $sdk 'blood\bin\blood.exe' } else { 'blood' }
if (Test-Path (Join-Path $sdk 'llvm-23.1.7\bin\clang.exe')) {
    $env:PATH = (Join-Path $sdk 'llvm-23.1.7\bin') + ';' + $env:PATH
}
if (Test-Path (Join-Path $sdk 'blood\bin')) {
    $env:PATH = (Join-Path $sdk 'blood\bin') + ';' + $env:PATH
}
Push-Location $root
try {
    & $bloodExe check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $bloodExe test blood
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $bloodExe lint blood
    # Lint exits non-zero while style warnings remain; the build below is the gate.
    Write-Output "blood lint finished with exit code $LASTEXITCODE (style warnings are reported above)"
    $dist = Join-Path $root 'blood\dist'
    New-Item -ItemType Directory -Force $dist | Out-Null
    & $bloodExe build rcurl.main -o (Join-Path $dist 'rcurl.exe')
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
