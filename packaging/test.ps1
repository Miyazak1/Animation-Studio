param([string]$PreviousInstaller)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
$dir=Join-Path (Resolve-Path dist) "测试 安装-$([guid]::NewGuid())"
$exe=(Resolve-Path dist/Animation-Studio-4.1.0-win-x64.exe).Path
function Install-Demo([string]$Installer=$exe) {
    $p=Start-Process -FilePath $Installer -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /STUDIOTEST=1 /DIR=""$dir"" /LOG=""$dir.log""" -WindowStyle Hidden -Wait -PassThru
    if ($p.ExitCode -ne 0) {Get-Content "$dir.log" -Tail 10;throw 'Installer failed'}
}
if ($PreviousInstaller) {
    $old=(Resolve-Path -LiteralPath $PreviousInstaller).Path
    if ((Get-FileHash -LiteralPath $old).Hash -ne '4d12333710daa053658b4177bcaa1940704afca063d2c289c9fd660031c2ff45' -and (Get-FileHash -LiteralPath $old).Hash -ne '21e818499d81b1c8f4735a0b069ac431743228a30234b7b070470e41489248e9') {throw 'Expected the published 3.5 or 4.0 installer'}
    Install-Demo $old
} else { Install-Demo }
$db="$dir/制作总控/studio.sqlite3"
$python="$dir/.venv/Scripts/python.exe"
$tool="$dir/local-tools/studio.py"
function Get-ProjectSnapshot {
    $state = & $python -B $tool snapshot | ConvertFrom-Json
    if ($LASTEXITCODE -or !$state.ok -or !$state.data.items.Count) {throw 'Could not read the demo project'}
    return ($state.data.items | Select-Object id,sha,state,active | ConvertTo-Json -Compress)
}
$initial=Get-ProjectSnapshot
$before=(Get-FileHash $db).Hash
Install-Demo
if ((Get-FileHash $db).Hash -ne $before) {throw 'Workspace changed'}
if ($initial -ne (Get-ProjectSnapshot)) {throw 'Project versions changed after migration'}
if ((Get-Item "$dir/AnimationStudio.exe").VersionInfo.FileVersion -ne '4.1.0.0') {throw 'Unexpected application version'}
foreach ($test in 'test_editing.py','test_spatial.py','test_routes.py','test_blender_bridge.py') {
    & $python -B "$dir/local-tools/$test"
    if ($LASTEXITCODE) {throw "Installed test failed: $test"}
}
$p=Start-Process -FilePath "$dir/AnimationStudio.exe" -WorkingDirectory $dir -ArgumentList '--check' -WindowStyle Hidden -PassThru
if (!$p.WaitForExit(60000) -or $p.ExitCode -ne 0) {throw 'UI check failed'}
$results=Get-Content "$dir/制作总控/V41检查.txt"
if ($results.Count -ne 35 -or ($results | Where-Object {$_ -notmatch '"errors":\[\]' -or $_ -match '"wide":true|"failed":[1-9]'})) {throw 'Unexpected UI results'}
Write-Host 'Install, upgrade and 35 UI checks passed'
