param(
    [Parameter(Mandatory)][string]$App,
    [Parameter(Mandatory)][string]$MakeAppx
)
$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\.."
$appRoot = (Resolve-Path -LiteralPath $App).Path
$packTool = (Resolve-Path -LiteralPath $MakeAppx).Path
$version = (Get-Content -LiteralPath "$appRoot\_internal\VERSION" -Raw).Trim()
if ($version -notmatch '^\d+\.\d+\.\d+$') {throw 'Use a numeric desktop version.'}
$executable = 'RepoSync.exe'
if (!(Test-Path -LiteralPath (Join-Path $appRoot $executable) -PathType Leaf)) { $executable = 'Branchport.exe' }
$stage = Join-Path (Resolve-Path build).Path ('msix-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory "$stage\Assets" | Out-Null
Copy-Item -LiteralPath "$appRoot\$executable","$appRoot\_internal" -Destination $stage -Recurse
Add-Type -AssemblyName System.Drawing
$logo = [Drawing.Image]::FromFile((Resolve-Path assets/Branchport-Logo.png).Path)
try {
    foreach ($size in 44,50,150) {
        $bitmap = [Drawing.Bitmap]::new($size,$size)
        $graphics = [Drawing.Graphics]::FromImage($bitmap)
        try {
            $graphics.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $graphics.DrawImage($logo,0,0,$size,$size)
            $bitmap.Save("$stage\Assets\Logo$size.png",[Drawing.Imaging.ImageFormat]::Png)
        } finally { $graphics.Dispose(); $bitmap.Dispose() }
    }
} finally { $logo.Dispose() }
@"
<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
 xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
 xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
 IgnorableNamespaces="uap rescap">
  <Identity Name="SubhanStore.RepoSync" Publisher="CN=033AC539-6559-4258-97EB-6268BC2B6B91" Version="$version.0" ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>RepoSync</DisplayName>
    <PublisherDisplayName>S. Tech Studio</PublisherDisplayName>
    <Description>Manage and synchronize Git repositories on Windows.</Description>
    <Logo>Assets\Logo50.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources><Resource Language="en-us" /></Resources>
  <Applications>
    <Application Id="RepoSync" Executable="$executable" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="RepoSync" Description="Manage and synchronize Git repositories."
        Square44x44Logo="Assets\Logo44.png" Square150x150Logo="Assets\Logo150.png" BackgroundColor="transparent" />
    </Application>
  </Applications>
  <Capabilities><rescap:Capability Name="runFullTrust" /></Capabilities>
</Package>
"@ | Set-Content -LiteralPath "$stage\AppxManifest.xml" -Encoding utf8
$output = Join-Path (Resolve-Path dist).Path "RepoSync-$version.0-x64.msix"
& $packTool pack /d $stage /p $output /o
if ($LASTEXITCODE) {throw "MakeAppx failed ($LASTEXITCODE)"}
Get-FileHash -LiteralPath $output

