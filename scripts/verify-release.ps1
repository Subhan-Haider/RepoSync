param([string]$Installer = "dist/Branchport-Setup.exe")
$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\.."
$target = 'build\verify-' + [guid]::NewGuid().ToString('N')
$setup = Start-Process -FilePath (Resolve-Path -LiteralPath $Installer).Path -ArgumentList "/S /extract /D=$((Join-Path $PWD $target))"  -WindowStyle Hidden -Wait -PassThru
if ($setup.ExitCode -ne 0) { throw 'Installer extraction failed' }
python scripts/verify-icons.py "$Installer" "$target/Branchport.exe"
if ($LASTEXITCODE) { throw 'Executable icon verification failed' }
$app = Start-Process -FilePath "$target\Branchport.exe" -WorkingDirectory $target -ArgumentList '--smoke' -WindowStyle Hidden -PassThru
if (!$app.WaitForExit(90000) -or $app.ExitCode -ne 0) { throw 'Packaged application failed smoke test' }
foreach ($file in 'backup-history.csv','backup-manifest.json','README.txt','repositories.csv','repositories.json','repositories.xlsx','sync-history.csv') {
    if (!(Test-Path -LiteralPath "$target\smoke-data\Reports\$file")) { throw "Missing report $file" }
}
$hash = (Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $([IO.Path]::GetFileName($Installer))" | Set-Content dist\SHA256SUMS.txt -Encoding ascii
