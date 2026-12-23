$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot\.."
$stage = Join-Path 'dist' ('v' + (Get-Content VERSION -Raw).Trim())
if (Test-Path $stage) { $stage += '-' + [guid]::NewGuid().ToString('N').Substring(0,8) }
Write-Host "Staging desktop app in $stage"
python -m PyInstaller --distpath $stage --clean --collect-all winrt --hidden-import _cffi_backend --windowed --icon assets/Branchport.ico --add-data "VERSION;." --add-data "src/fonts;fonts" --add-data "src/icons;icons" --name Branchport --exclude-module numpy --exclude-module pandas --exclude-module matplotlib --exclude-module scipy --exclude-module tkinter --exclude-module PIL src/app.py
if ($LASTEXITCODE) {throw "Packaging failed"}
python -c "import zipfile,pathlib,sys;root=pathlib.Path(sys.argv[1])/'Branchport';z=zipfile.ZipFile('build/package.zip','w',8);[z.write(f,f.relative_to(root)) for f in root.rglob('*') if f.is_file()];z.close()" $stage
if ($LASTEXITCODE) {throw "Compression failed"}
$version = (Get-Content VERSION -Raw).Trim()
$numeric = ($version -split '[-+]')[0]
(Get-Content scripts/Setup.cs -Raw).Replace('BUILD_NUMBER',$numeric).Replace('VERSION_TEXT',$version) | Set-Content build/Setup.cs -Encoding utf8
& "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /target:winexe /win32icon:assets\Branchport.ico /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /resource:build\package.zip,package /out:dist\Branchport-Setup.exe build\Setup.cs scripts\Upgrade.cs
if ($LASTEXITCODE) {throw "Setup compilation failed"}

