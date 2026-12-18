#requires -Version 7.4
param([ValidateSet('Status','Install','Restore')]$Action='Status')
$ErrorActionPreference='Stop'
if (!$IsWindows -or ![Environment]::Is64BitProcess) { throw '需要 64 位 Windows' }
$base=Join-Path $env:ProgramFiles 'Hihonornote'
$exe=Join-Path $base 'Hihonornote.exe'
$live=Join-Path $base 'resources/app.asar'
$backup=Join-Path $env:ProgramFiles 'HonorConnectRepro-5.5.1.104-631bd0de.asar.bak'
$lock=Get-Content "$PSScriptRoot/../baseline.json" -Raw | ConvertFrom-Json
$lab=Join-Path $env:LOCALAPPDATA 'HonorConnectLab'
$copy=Join-Path $lab 'v4.3.2'
$record=Join-Path $lab 'default-links-v4.1.0.json'
$w=New-Object -ComObject WScript.Shell
$paths=[ordered]@{}
foreach($folder in 'Desktop','Startup'){
    $dir=$w.SpecialFolders.Item($folder)
    if (!$dir -or !(Test-Path -LiteralPath $dir -PathType Container)) { throw "找不到目录 $folder" }
    $paths[$folder]=Join-Path $dir '荣耀互联 V4.lnk'
}
function Read-Digest($path){
    if (Test-Path -LiteralPath $path -PathType Leaf) { return (Get-FileHash -LiteralPath $path).Hash }
    return 'missing'
}
function Get-ArchiveState {
    if ((Read-Digest $exe) -ne $lock.exe) { return 'unknown' }
    $h=Read-Digest $live
    if ($h -eq $lock.app_asar) { return 'official' }
    if ($h -eq $lock.v4_asar) { return 'v4.3.2' }
    if ($h -eq $lock.v431_asar) { return 'v4.3.1' }
    if ($h -eq $lock.trial_asar) { return 'v4.3.0' }
    if ($h -eq $lock.previous_asar) { return 'v4.1.0' }
    return 'unknown'
}
function Get-LinkState($path){
    if (!(Test-Path -LiteralPath $path)) { return 'missing' }
    $s=$w.CreateShortcut($path)
    if ($s.TargetPath -eq $exe -and $s.WorkingDirectory -eq $base -and !$s.Arguments) { return 'match' }
    return 'other'
}
function Invoke-ArchiveSwitch {
    $script=Join-Path $PSScriptRoot 'switch-archive.ps1'
    $ps=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $p=Start-Process -FilePath $ps -ArgumentList ('-NoProfile -NonInteractive -File "'+$script+'" -Action '+$Action) -Verb RunAs -WindowStyle Hidden -Wait -PassThru
    if ($p.ExitCode -ne 0) { throw "管理员操作未成功，退出码 $($p.ExitCode)，请核查 Status" }
}
$state=Get-ArchiveState
if ($Action -ne 'Status'){
    if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw '请从普通用户 PowerShell 调用' }
    if ($state -eq 'unknown') { throw '版本不匹配，未修改' }
    if (Get-Process Hihonornote -ErrorAction SilentlyContinue) { throw '请先保存并关闭客户端' }
    $owned=@{}
    if (Test-Path -LiteralPath $record) { $owned=Get-Content -LiteralPath $record -Raw|ConvertFrom-Json -AsHashtable }
    if ($Action -eq 'Install'){
        foreach($key in $paths.Keys){
            $path=$paths[$key]
            if ((Test-Path -LiteralPath $path) -and ((Get-LinkState $path) -ne 'match' -or $owned[$key] -ne (Read-Digest $path))) { throw "已有非本工具管理的快捷方式 $path" }
        }
        if ($state -in 'official','v4.1.0','v4.3.0','v4.3.1'){
            py -3 -I "$PSScriptRoot/../.agents/skills/honor-frontend/scripts/build.py" verify --out $copy
            if ($LASTEXITCODE -ne 0) { throw '副本未通过校验' }
            Invoke-ArchiveSwitch
        }
        if ((Get-ArchiveState) -ne 'v4.3.2' -or (Read-Digest $backup) -ne $lock.app_asar) { throw '安装或备份未通过核验' }
        # OfficeCenter handles silent login. A foreground shortcut opens Device Center.
        if (Test-Path -LiteralPath $paths.Startup) {
            Write-Warning '旧版登录快捷方式仍存在，请按 docs/default-entry.md 核对后移出启动目录。'
        }
        $path=$paths.Desktop
        if (!(Test-Path -LiteralPath $path)){
            $s=$w.CreateShortcut($path)
            $s.TargetPath=$exe
            $s.WorkingDirectory=$base
            $s.IconLocation="$exe,0"
            $s.Description='荣耀互联 · 设备中心'
            $s.Save()
            if ((Get-LinkState $path) -ne 'match') { throw "快捷方式核验失败 $path" }
            $owned.Desktop=Read-Digest $path
            $owned | ConvertTo-Json | Set-Content -LiteralPath $record -Encoding utf8
        }
    } else {
        if ($state -in 'v4.3.2','v4.1.0','v4.3.0','v4.3.1') { Invoke-ArchiveSwitch }
        if ((Get-ArchiveState) -ne 'official') { throw '原版还原失败' }
        foreach($key in $paths.Keys){
            $path=$paths[$key]
            if ($owned[$key] -and (Test-Path -LiteralPath $path)){
                if ((Get-LinkState $path) -eq 'match' -and $owned[$key] -eq (Read-Digest $path)) {
                    Remove-Item -LiteralPath $path
                } else { Write-Warning "保留已变更的快捷方式 $path" }
            }
        }
    }
}
$clients=@(Get-Process Hihonornote -ErrorAction SilentlyContinue)
[pscustomobject]@{
    Archive=Get-ArchiveState
    BackupVerified=((Read-Digest $backup) -eq $lock.app_asar)
    Desktop=Get-LinkState $paths.Desktop
    Startup=Get-LinkState $paths.Startup
    OfficeBoot=Get-ItemPropertyValue HKCU:\SOFTWARE\HONOR\OfficeCenter IsBootStart -ErrorAction SilentlyContinue
    InstalledProcesses=@($clients|Where-Object Path -eq $exe).Count
    OtherProcesses=@($clients|Where-Object Path -ne $exe).Count
}
