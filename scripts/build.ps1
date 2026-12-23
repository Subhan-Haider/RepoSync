$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot\.."
$stage = Join-Path 'dist' ('v' + (Get-Content VERSION -Raw).Trim())
if (Test-Path $stage) { $stage += '-' + [guid]::NewGuid().ToString('N').Substring(0,8) }
Write-Host "Staging desktop app in $stage"
python -m PyInstaller --distpath $stage --clean --collect-all winrt --hidden-import _cffi_backend --windowed --icon assets/Branchport.ico --add-data "VERSION;." --add-data "src/fonts;fonts" --add-data "src/icons;icons" --name Branchport --exclude-module numpy --exclude-module pandas --exclude-module matplotlib --exclude-module scipy --exclude-module tkinter --exclude-module PIL src/app.py
if ($LASTEXITCODE) {throw "Packaging failed"}
& "$PSScriptRoot\package.ps1" -App "$stage\Branchport"
