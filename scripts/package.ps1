param([Parameter(Mandatory=$true)][string]$App, [switch]$TestInstall, [string]$Output)
$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\.."
$App=(Resolve-Path -LiteralPath $App).Path
$version=(Get-Content VERSION -Raw).Trim()
if ((Get-Content "$App\_internal\VERSION" -Raw).Trim() -ne $version) { throw "Application version mismatch" }
$numeric=($version -split '[-+]')[0]
python scripts/notices.py "$App"
if ($LASTEXITCODE) {throw 'Notice collection failed'}
$agreement=@("RepoSync $version   |   Maintained by Subhan-Haider on GitHub","https://github.com/Subhan-Haider/RepoSync","https://github.com/Subhan-Haider/RepoSync/issues","Apache License 2.0 applies to RepoSync. No separate EULA. Privacy and third-party notices below are informational.",(Get-Content LICENSE -Raw),(Get-Content docs/PRIVACY.md -Raw),(Get-Content "$App\_internal\Legal\THIRD-PARTY.txt" -Raw))
[IO.File]::WriteAllText("$PWD\build\agreement.txt",(($agreement -join [Environment]::NewLine) -replace "\r?\n",[Environment]::NewLine),[Text.Encoding]::Unicode)
$items=Get-ChildItem -LiteralPath $App -File -Recurse
$bytes=[int64](($items | Measure-Object Length -Sum).Sum + 8MB)
$paths=$items | ForEach-Object { $_.FullName.Substring($App.Length+1) }
$paths | Set-Content build/installed.files -Encoding utf8
$remove=foreach($file in $paths){if ($file -ne 'RepoSync.exe'){'Delete "$INSTDIR\'+$file.Replace('$','$$')+'"'}}
$remove+=Get-ChildItem -LiteralPath $App -Directory -Recurse | Sort-Object { $_.FullName.Length } -Descending | ForEach-Object {'RMDir "$INSTDIR\'+$_.FullName.Substring($App.Length+1).Replace('$','$$')+'"'}
$remove | Set-Content build/remove-files.nsh -Encoding utf8
(Get-Content scripts/Setup.cs -Raw).Replace('BUILD_NUMBER',$numeric).Replace('VERSION_TEXT',$version) | Set-Content build/Setup.cs -Encoding utf8
& "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:exe /platform:x64 /out:build\Bridge.exe build\Setup.cs scripts\Upgrade.cs
if ($LASTEXITCODE) { throw 'Setup helper compilation failed' }
Add-Type -AssemblyName System.Drawing
$image=[Drawing.Image]::FromFile("$PWD\assets\Branchport-Logo.png")
foreach($type in 'header','welcome'){
    $wide=$type -eq 'header'
    if($wide){$w=150;$h=57;$size=38;$x=95;$y=10}else{$w=164;$h=314;$size=78;$x=43;$y=78}
    $bitmap=[Drawing.Bitmap]::new($w,$h,[Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g=[Drawing.Graphics]::FromImage($bitmap)
    $g.Clear($(if($wide){[Drawing.Color]::White}else{[Drawing.Color]::FromArgb(247,248,250)}))
    $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.DrawImage($image,$x,$y,$size,$size)
    if(!$wide){$g.DrawString('RepoSync',[Drawing.Font]::new('Segoe UI',15,[Drawing.FontStyle]::Bold),[Drawing.Brushes]::MidnightBlue,23,166)}
    $bitmap.Save("$PWD\build\$type.bmp",[Drawing.Imaging.ImageFormat]::Bmp)
    $g.Dispose()
    $bitmap.Dispose()
}
$image.Dispose()
$nsis=@("$env:ProgramFiles\NSIS\makensis.exe",[IO.Path]::Combine([Environment]::GetFolderPath('ProgramFilesX86'),'NSIS','makensis.exe'),"$env:LOCALAPPDATA\electron-builder\Cache\nsis\nsis-3.0.4.1\makensis.exe") | Where-Object {Test-Path $_} | Select-Object -First 1
if (!$nsis) { $nsis = (Get-Command makensis.exe -CommandType Application -ErrorAction SilentlyContinue).Source }
if(!$nsis){throw 'Install NSIS 3 with Modern UI 2 to build the Windows wizard.'}
$source = 'scripts\Branchport.nsi'
if ($TestInstall) {
    $id = [guid]::NewGuid().ToString('N')
    $source = 'build\test.nsi'
    $key = "Software\RepoSyncTests\$id"
    $script = (Get-Content scripts/Branchport.nsi -Raw).Replace('Software\Microsoft\Windows\CurrentVersion\Uninstall\RepoSync',$key)
    $script = $script.Replace('..\dist\RepoSync-Setup.exe','..\build\test-setup.exe')
    $script = $script.Replace(' IfSilent 0 +3', " StrCpy $"+'Desk 0'+"`n StrCpy $"+'Menu 0'+"`n StrCpy $"+'Keep 1'+"`n Return`n IfSilent 0 +3")
    $script = $script.Replace('$DESKTOP\RepoSync.lnk','$INSTDIR\test-desk.lnk').Replace('$SMPROGRAMS\RepoSync.lnk','$INSTDIR\test-menu.lnk')
    $script = $script.Replace('Software\Microsoft\Windows\CurrentVersion\Run',"$key\startup")
    $script | Set-Content $source -Encoding utf8
    (Get-Content build/Setup.cs -Raw).Replace('Software\Microsoft\Windows\CurrentVersion\Uninstall\RepoSync',$key) | Set-Content build/test.cs -Encoding utf8
    & "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:exe /platform:x64 /out:build\Bridge.exe build\test.cs scripts\Upgrade.cs
    if($LASTEXITCODE){throw 'Test helper compilation failed'}
}
$outputDefine = @()
if ($Output -and !$TestInstall) { $outputDefine += "/DOUTPUT=$([IO.Path]::GetFullPath($Output))" }
& $nsis /V2 @outputDefine "/DAPP=$App" "/DVERSION=$version" "/DNUMERIC=$numeric" "/DBYTES=$bytes" "/DMIB=$([Math]::Ceiling($bytes/1MB))" "/DKIB=$([Math]::Ceiling($bytes/1KB))" $source
if($LASTEXITCODE){throw 'Wizard compilation failed'}
