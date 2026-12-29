$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .venv/Scripts/python.exe)) {
    python -m venv .venv
    if ($LASTEXITCODE) {throw 'Python 3.11+ required'}
}
$py=(Resolve-Path .venv/Scripts/python.exe).Path
& $py -m pip install 'Pillow>=11'
if ($LASTEXITCODE) {throw 'Pillow installation failed'}
if (!(Test-Path studio-host/sdk/lib/net462/Microsoft.Web.WebView2.Core.dll)) {
    $zip='studio-host/WebView2.zip'
    if (!(Test-Path $zip)) {
        Invoke-WebRequest 'https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2903.40/microsoft.web.webview2.1.0.2903.40.nupkg' -OutFile $zip
    }
    if ((Get-FileHash $zip).Hash -ne 'EF128016DD1E51C59178C827ED5B8AA3322C57AFA8675D930F8109505542AD74') {throw 'WebView2 SDK hash mismatch'}
    Expand-Archive $zip -DestinationPath studio-host/sdk -Force
}
& ./studio-host/build.ps1
Copy-Item Studio3.exe AnimationStudio.exe -Force
Copy-Item Studio3.exe.config AnimationStudio.exe.config -Force
if (!(Test-Path '制作总控/studio.sqlite3')) {
    & $py -B examples/init_demo.py
    if ($LASTEXITCODE) {throw 'Demo initialization failed'}
}
@{mcpServers=@{animation_studio=@{command=$py;args=@('-E','-s','-B',(Resolve-Path local-tools/agent_mcp.py).Path)}}}|ConvertTo-Json -Depth 6|Set-Content local-tools/animation-studio.mcp.json -Encoding utf8NoBOM
Write-Host 'Ready: .\AnimationStudio.exe'
