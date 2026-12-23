$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\.."
$version = (Get-Content VERSION -Raw).Trim()
$stage = Get-ChildItem dist -Directory -Filter "v$version*" |
    Where-Object {Test-Path "$($_.FullName)\Branchport\_internal\VERSION"} |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
$app = Join-Path $stage.FullName Branchport
& "$PSScriptRoot\package.ps1" -App $app -TestInstall
$root = Join-Path (Resolve-Path build).Path ("isolated install " + [guid]::NewGuid().ToString('N'))
foreach ($pass in 1,2) {
    $proc=Start-Process -FilePath ".\build\test-setup.exe" -ArgumentList "/S /D=$root" -WindowStyle Hidden -PassThru -Wait
    if ($proc.ExitCode -ne 0 -or !(Test-Path "$root\Setup.exe") -or !(Test-Path "$root\Branchport.exe")) { throw "Installation $pass failed with exit $($proc.ExitCode)" }
    if ($pass -eq 1) { Set-Content "$root\keep.txt" -Value 'Preserve' }
}
$proc=Start-Process -FilePath "$root\Setup.exe" -ArgumentList '/S' -WindowStyle Hidden -PassThru -Wait
if ($proc.ExitCode -ne 0 -or (Test-Path "$root\Branchport.exe") -or (Test-Path "$root\_internal") -or (Get-Content "$root\keep.txt") -ne 'Preserve') {throw 'Uninstall verification failed'}
Write-Output 'PASS isolated clean installation, upgrade, removal and unrelated file preservation'
