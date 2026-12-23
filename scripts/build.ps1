$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot\.."
python -m PyInstaller --clean --noconfirm --windowed --add-data "src/fonts;fonts" --name Branchport --exclude-module numpy --exclude-module pandas --exclude-module matplotlib --exclude-module scipy --exclude-module tkinter --exclude-module PIL src/app.py
if ($LASTEXITCODE) {throw "Packaging failed"}
python -c "import zipfile,pathlib;root=pathlib.Path('dist/Branchport');z=zipfile.ZipFile('build/package.zip','w',8);[z.write(f,f.relative_to(root)) for f in root.rglob('*') if f.is_file()];z.close()"
if ($LASTEXITCODE) {throw "Compression failed"}
& "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /target:winexe /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /resource:build\package.zip,package /out:dist\Branchport-Setup.exe scripts\Setup.cs
if ($LASTEXITCODE) {throw "Setup compilation failed"}

