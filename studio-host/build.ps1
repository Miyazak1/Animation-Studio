$ErrorActionPreference="Stop"
Set-Location (Split-Path $PSScriptRoot)
$b='studio-host/bin'
New-Item -ItemType Directory -Force -Path $b|Out-Null
if(Test-Path 'studio-host/sdk'){
foreach($asset in 'studio-host/sdk/lib/net462/Microsoft.Web.WebView2.Core.dll','studio-host/sdk/lib/net462/Microsoft.Web.WebView2.WinForms.dll','studio-host/sdk/runtimes/win-x64/native/WebView2Loader.dll','studio-host/sdk/LICENSE.txt','studio-host/sdk/NOTICE.txt'){
    $target=Join-Path $b (Split-Path -Leaf $asset)
    if(!(Test-Path -LiteralPath $target) -or (Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath $asset).Hash){
        Copy-Item -LiteralPath $asset -Destination $target -Force
    }
}
}
$cc="$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe"
& $cc /nologo /platform:x64 /codepage:65001 /target:winexe /out:Studio3.exe '/win32icon:studio-ui\Animation-Studio.ico' /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll '/r:studio-host\bin\Microsoft.Web.WebView2.Core.dll' '/r:studio-host\bin\Microsoft.Web.WebView2.WinForms.dll' '.\studio-host\Studio.cs' '.\studio-host\Layout.cs'
if($LASTEXITCODE){throw 'Build failed'}
Copy-Item 'studio-host/host.config' -Destination 'Studio3.exe.config' -Force
