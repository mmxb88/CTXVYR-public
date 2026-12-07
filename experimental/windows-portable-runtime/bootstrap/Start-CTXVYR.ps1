# CTXVYR experimental first-launch bootstrap. Trusted local folder required.
[CmdletBinding()]
param(
    [ValidateSet('fr','en')][string]$Language='fr',
    [switch]$Offline,
    [switch]$Consent,
    [switch]$Check,
    [switch]$SelfTest
)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$root=$PSScriptRoot
$work=$null
$code=2
$items=@(
    @{Name='python-3.13.17-amd64.zip';Bytes=31162518;Hash='b26ca4b4ee51e157836049934d2b8eabd55939be296f3130254251b6df96ec2f';Url='https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.zip'},
    @{Name='CTXVYR-R192-Windows-Quick-Demo.zip';Bytes=399458;Hash='b61dfa34a7126fb18a569b1eab0cf038163848071fdb007421ba4235271a5a07';Url='https://raw.githubusercontent.com/mmxb88/CTXVYR-public/0e407fb8ba94170133d15e6b9672688c938b8795/dist/windows-quick-demo/CTXVYR-R192-Windows-Quick-Demo.zip'}
)
function Assert-Ordinary([string]$Path,[bool]$Directory) {
    $item=Get-Item -LiteralPath $Path -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or $item.PSIsContainer -ne $Directory) {
        throw 'Unsupported file or directory (reparse point or wrong type)'
    }
}
function Assert-Pinned([string]$Path,$Spec) {
    Assert-Ordinary $Path $false
    if ((Get-Item -LiteralPath $Path).Length -ne $Spec.Bytes -or
        (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Spec.Hash) {
        throw ('Integrity check failed: '+$Spec.Name)
    }
}
function Fetch-Pinned($Spec,[string]$Destination) {
    # Fixed HTTPS URLs, no redirects, bounded bytes and cancellation.
    Add-Type -AssemblyName System.Net.Http
    $handler=[Net.Http.HttpClientHandler]::new()
    $handler.AllowAutoRedirect=$false
    $client=[Net.Http.HttpClient]::new($handler)
    $cancel=[Threading.CancellationTokenSource]::new([TimeSpan]::FromSeconds(120))
    $response=$null;$input=$null;$output=$null
    $partial=$Destination+'.partial-'+[guid]::NewGuid().ToString('N')
    try {
        Write-Host ('DOWNLOAD '+$Spec.Name)
        $response=$client.GetAsync($Spec.Url,[Net.Http.HttpCompletionOption]::ResponseHeadersRead,$cancel.Token).GetAwaiter().GetResult()
        if ([int]$response.StatusCode -ne 200) { throw 'Unexpected HTTP status' }
        $length=$response.Content.Headers.ContentLength
        if ($null -ne $length -and $length -ne $Spec.Bytes) { throw 'Unexpected download length' }
        $input=$response.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
        $output=[IO.File]::Open($partial,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        $buffer=New-Object byte[] 65536
        [long]$total=0
        while (($n=$input.ReadAsync($buffer,0,$buffer.Length,$cancel.Token).GetAwaiter().GetResult()) -gt 0) {
            $total+=$n
            if ($total -gt $Spec.Bytes) { throw 'Download exceeds pinned size' }
            $output.Write($buffer,0,$n)
        }
        $output.Dispose();$output=$null
        Assert-Pinned $partial $Spec
        [IO.File]::Move($partial,$Destination)
    } finally {
        if ($output) {$output.Dispose()}
        if ($input) {$input.Dispose()}
        if ($response) {$response.Dispose()}
        $cancel.Dispose();$client.Dispose();$handler.Dispose()
        if (Test-Path -LiteralPath $partial) {Remove-Item -LiteralPath $partial -Force}
    }
}
try {
    if ($env:OS -ne 'Windows_NT' -or -not [Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
        throw 'Native Windows x64 PowerShell required'
    }
    if ($Check -and $SelfTest) {throw 'Choose Check or SelfTest, not both'}
    Assert-Ordinary $root $true
    $cache=Join-Path $root 'cache'
    if (Test-Path -LiteralPath $cache) {Assert-Ordinary $cache $true}
    $missing=@()
    foreach ($spec in $items) {
        $path=Join-Path $cache $spec.Name
        if (Test-Path -LiteralPath $path) {Assert-Pinned $path $spec}
        else {$missing+=,$spec}
    }
    if ($missing.Count) {
        if ($Offline) {throw 'Offline cache incomplete; no download attempted'}
        if (-not $Consent) {
            if ($Language -eq 'fr') {
                Write-Host 'Premier demarrage : telecharger Python (31,2 Mo) depuis python.org et CTXVYR depuis GitHub.'
                $answer=Read-Host 'Autoriser les telechargements manquants ? Tapez OUI'
                if ($answer -cne 'OUI') {throw 'Consentement absent; aucun telechargement'}
            } else {
                Write-Host 'First launch: download Python (31.2 MB) from python.org and CTXVYR from GitHub.'
                $answer=Read-Host 'Allow missing downloads? Type YES'
                if ($answer -cne 'YES') {throw 'Consent absent; no download'}
            }
        }
        if (-not (Test-Path -LiteralPath $cache)) {[void][IO.Directory]::CreateDirectory($cache)}
        Assert-Ordinary $cache $true
        foreach ($spec in $missing) {Fetch-Pinned $spec (Join-Path $cache $spec.Name)}
    }
    foreach ($spec in $items) {Assert-Pinned (Join-Path $cache $spec.Name) $spec}
    Write-Host 'CACHE_VERIFIED'
    # Extract both exact pinned archives anew for every run. Never execute
    # persistent extracted runtime files or overwrite an existing work tree.
    $work=Join-Path $root ('work-'+[guid]::NewGuid().ToString('N'))
    if (Test-Path -LiteralPath $work) {throw 'Work directory already exists'}
    [void][IO.Directory]::CreateDirectory($work)
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $runtime=Join-Path $work 'runtime'
    $kit=Join-Path $work 'kit'
    [IO.Compression.ZipFile]::ExtractToDirectory((Join-Path $cache $items[0].Name),$runtime)
    [IO.Compression.ZipFile]::ExtractToDirectory((Join-Path $cache $items[1].Name),$kit)
    $local=Join-Path $runtime 'python.exe'
    Assert-Ordinary $local $false
    $env:PATH="$env:SystemRoot\System32;$env:SystemRoot"
    foreach ($name in @('PYTHONHOME','PYTHONPATH','TCL_LIBRARY','TK_LIBRARY','PYTHONUSERBASE','VIRTUAL_ENV')) {
        Remove-Item "Env:$name" -ErrorAction SilentlyContinue
    }
    Push-Location -LiteralPath $kit
    try {
        if ($Check) {
            & $local -I -B (Join-Path $kit 'launch.py') --lang $Language --check
        } elseif ($SelfTest) {
            $test=@'
import pathlib,sys,time,tkinter as tk
rootpath=pathlib.Path(sys.argv[1]).resolve()
runtime=pathlib.Path(sys.argv[2]).resolve()
assert pathlib.Path(sys.executable).resolve().parent==runtime
assert pathlib.Path(tk.__file__).resolve().is_relative_to(runtime)
sys.path.insert(0,str(rootpath))
import launch
root=tk.Tk()
root.withdraw()
try:
    app=launch.build_app(root,sys.argv[3])
    for mode in ('lookup','verify-correct','verify-incorrect'):
        app.buttons[mode].invoke()
        deadline=time.monotonic()+45
        while app.busy and time.monotonic()<deadline:
            root.update()
            time.sleep(.02)
        assert not app.busy and app.last_result is not None
        r=app.last_result['result']
        assert r['status']==('rejected' if mode=='verify-incorrect' else 'accepted')
        assert r['journal_unchanged'] is True and r['action_authorized'] is False
        print('BOOTSTRAP_REAL '+mode,flush=True)
finally:
    root.destroy()
'@
            $testpath=Join-Path $work 'selftest.py'
            [IO.File]::WriteAllText($testpath,$test,[Text.Encoding]::ASCII)
            & $local -I -B $testpath $kit $runtime $Language
        } else {
            & $local -I -B (Join-Path $kit 'launch.py') --lang $Language
        }
        if ($LASTEXITCODE -ne 0) {throw 'Local CTXVYR process failed'}
        $code=0
    } finally {Pop-Location}
} catch {
    Write-Host ('CTXVYR REFUSED: '+$_.Exception.Message)
} finally {
    if ($work -and (Test-Path -LiteralPath $work)) {
        try {Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction Stop}
        catch {Write-Host 'Temporary work cleanup failed; remove the trusted work folder manually.';$code=2}
    }
}
exit $code
