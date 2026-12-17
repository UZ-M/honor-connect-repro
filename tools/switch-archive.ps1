#requires -Version 5.1
#requires -RunAsAdministrator
param([Parameter(Mandatory)][ValidateSet('Install','Restore')]$Action)
$ErrorActionPreference='Stop'
if (![Environment]::Is64BitProcess) { throw '64-bit Windows required' }
$base=Join-Path ([Environment]::GetFolderPath('ProgramFiles')) 'Hihonornote'
$res=Join-Path $base 'resources'
$exe=Join-Path $base 'Hihonornote.exe'
$live=Join-Path $res 'app.asar'
$backup=Join-Path ([Environment]::GetFolderPath('ProgramFiles')) 'HonorConnectRepro-5.5.1.104-631bd0de.asar.bak'
$inputFile=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'HonorConnectLab\v4.3.2\resources\app.asar'
$official='631bd0dec0841850f734bb55bcd06e833f7dfca2aabb5a2bb3b5a9a0374c5493'
$previousHash='ce6735708e5f13045cefabf01396208acfbef7603732378f1a688f73e3b77e20'
$v431='a83eb43fac034d278c2c74daf1846d377ae3656d16a952ce5adf11e1f20eb92e'
$patched='e5c34b150bc4e25b335d56592f8b37714acafa06efefdaf1a703b5060c26ebc7'
$trial='7cadcc1baf2bd32860b7ac6bc832f9693388d32d1a73dbf1e06739173c7fd642'
$exeHash='a8e371771599503464e4b5f8b446044b23f115167216c9b052ad68af3b020226'
function Assert-PlainFileOrDirectory($path) {
    if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected link: $path" }
}
function Assert-FileHash($path,$expected) {
    Assert-PlainFileOrDirectory $path
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected) { throw "Version mismatch: $path" }
}
function Assert-Idle {
    if (Get-Process Hihonornote -ErrorAction SilentlyContinue) { throw 'Close the client first' }
}
Assert-Idle
Assert-PlainFileOrDirectory $base
Assert-PlainFileOrDirectory $res
Assert-FileHash $exe $exeHash
if ((Get-AuthenticodeSignature -FilePath $exe).Status -ne 'Valid') { throw 'Invalid publisher signature' }
$from=(Get-FileHash -LiteralPath $live).Hash
if ($from -in @($previousHash,$trial,$v431)) { Assert-FileHash $backup $official }
if ($Action -eq 'Install') {
    if ($from -notin @($official,$previousHash,$trial,$v431)) { throw 'Unexpected source' }
    $to=$patched; $src=$inputFile
} else {
    if ($from -notin @($patched,$previousHash,$trial,$v431)) { throw 'Unexpected source' }
    $to=$official; $src=$backup
}
Assert-FileHash $live $from
Assert-FileHash $src $to
if (Test-Path -LiteralPath $backup) { Assert-FileHash $backup $official }
$tmp=Join-Path $res ([IO.Path]::GetRandomFileName())
$previous=Join-Path $res ([IO.Path]::GetRandomFileName())
try {
    [IO.File]::Copy($src,$tmp,$false)
    Assert-FileHash $tmp $to
    if ($Action -eq 'Install' -and !(Test-Path -LiteralPath $backup)) {
        [IO.File]::Copy($live,$backup,$false)
    }
    Assert-FileHash $backup $official
    Assert-FileHash $live $from
    Assert-Idle
    [IO.File]::Replace($tmp,$live,$previous)
    try {
        Assert-FileHash $live $to
        Assert-FileHash $previous $from
    } catch {
        [IO.File]::Replace($previous,$live,$tmp)
        throw
    }
    [IO.File]::Delete($previous)
} finally {
    if (Test-Path -LiteralPath $tmp) { [IO.File]::Delete($tmp) }
}
