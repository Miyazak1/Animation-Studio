param([switch]$FromIndex)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
New-Item -Type Directory -Force dist | Out-Null
function Get-PackageFile($url,$dest,$hash) {
    if (!(Test-Path $dest)) {Invoke-WebRequest $url -OutFile $dest}
    if ((Get-FileHash $dest).Hash -ne $hash) {throw "Invalid checksum for $dest"}
}
Get-PackageFile https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2903.40/microsoft.web.webview2.1.0.2903.40.nupkg studio-host/WebView2.zip EF128016DD1E51C59178C827ED5B8AA3322C57AFA8675D930F8109505542AD74
Expand-Archive studio-host/WebView2.zip studio-host/sdk -Force
& ./studio-host/build.ps1
Get-PackageFile https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip dist/python.zip 76F238F606250C87C6BEAC75DCCD35EE99070A13490555936ABB6CB64ECCE3D0
Get-PackageFile https://api.nuget.org/v3-flatcontainer/tools.innosetup/6.7.1/tools.innosetup.6.7.1.nupkg dist/inno.zip 00A5A07E8A4BD3A30364CB579D744677B37ADFC22E365099CB01B8BD1E651828
Expand-Archive dist/inno.zip dist/inno -Force
$wheel='pillow-12.2.0-cp313-cp313-win_amd64.whl'
if (!(Test-Path "dist/$wheel")) {
    $url=((Invoke-RestMethod https://pypi.org/pypi/pillow/12.2.0/json).urls | Where-Object filename -eq $wheel).url
}
Get-PackageFile $url "dist/$wheel" 390EDE346628CCC626E5730107CDE16C42D3836B89662A115A921F28440E6A3B
$dir="dist/stage-$([guid]::NewGuid())"
$source='HEAD'
if ($FromIndex) {
    $source=git write-tree
    if ($LASTEXITCODE) {throw 'Could not get the staged tree'}
}
git archive --format=zip --output=dist/files.zip $source -- studio-ui local-tools examples animation-production-control AGENTS.md CLAUDE.md GEMINI.md LICENSE README.md
if ($LASTEXITCODE) {throw 'Git archive failed'}
Expand-Archive dist/files.zip $dir
Copy-Item Studio3.exe "$dir/AnimationStudio.exe"
Copy-Item Studio3.exe.config "$dir/AnimationStudio.exe.config"
New-Item -Type Directory "$dir/studio-host/bin" -Force | Out-Null
foreach ($f in 'LICENSE.txt','NOTICE.txt','WebView2Loader.dll','Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll') {
    Copy-Item "studio-host/bin/$f" "$dir/studio-host/bin"
}
$rt="$dir/.venv/Scripts"
Expand-Archive dist/python.zip $rt
[IO.Compression.ZipFile]::ExtractToDirectory((Resolve-Path "dist/$wheel").Path,(Resolve-Path $rt).Path)
@('python313.zip','.','../../local-tools') | Set-Content "$rt/python313._pth" -Encoding ascii
Copy-Item packaging/initialize.py "$dir/examples"
& ./dist/inno/tools/ISCC.exe /Qp "/DSourceDir=$((Resolve-Path $dir).Path)" ./packaging/studio.iss
if ($LASTEXITCODE) {throw 'Installer build failed'}
$file='Animation-Studio-4.1.0-win-x64.exe'
"$((Get-FileHash dist/$file).Hash.ToLower())  $file" | Set-Content dist/SHA256SUMS.txt -Encoding ascii
