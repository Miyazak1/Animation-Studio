$ErrorActionPreference='Stop'
$dir=Join-Path (Resolve-Path dist) "测试 安装-$([guid]::NewGuid())"
$exe=(Resolve-Path dist/Animation-Studio-3.5.0-win-x64.exe).Path
function Install-Demo {
    $p=Start-Process -FilePath $exe -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /STUDIOTEST=1 /DIR=""$dir"" /LOG=""$dir.log""" -WindowStyle Hidden -Wait -PassThru
    if ($p.ExitCode -ne 0) {Get-Content "$dir.log" -Tail 10;throw 'Installer failed'}
}
Install-Demo
$db="$dir/制作总控/studio.sqlite3"
$before=(Get-FileHash $db).Hash
Install-Demo
if ((Get-FileHash $db).Hash -ne $before) {throw 'Workspace changed'}
$p=Start-Process -FilePath "$dir/AnimationStudio.exe" -WorkingDirectory $dir -ArgumentList '--check' -WindowStyle Hidden -PassThru
if (!$p.WaitForExit(60000) -or $p.ExitCode -ne 0) {throw 'UI check failed'}
$results=Get-Content "$dir/制作总控/V35检查.txt"
if ($results.Count -ne 33 -or ($results | Where-Object {$_ -notmatch '"errors":\[\]' -or $_ -match '"wide":true|"failed":[1-9]'})) {throw 'Unexpected UI results'}
Write-Host 'Install, upgrade and 33 UI checks passed'
