#requires -Version 7.4
[CmdletBinding()]
param(
  [string]$Dest = "$env:LOCALAPPDATA\HonorConnectLab\v4.1.0",
  [string]$Source = "$env:ProgramFiles\Hihonornote",
  [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
if (!$IsWindows -or ![Environment]::Is64BitProcess) { throw '需要 64 位 Windows PowerShell 7.4+' }
$destPath = (Get-Item -LiteralPath $Dest).FullName
$exe = Join-Path $destPath 'Hihonornote.exe'
$session = (Get-Process -Id $PID).SessionId
function Get-LocalClient {
  Get-Process -Name Hihonornote -ErrorAction SilentlyContinue | Where-Object SessionId -eq $session
}
function Confirm-ClientPath {
  $clients = @(Get-LocalClient)
  if (!$clients.Count) { throw '未检测到前端，无法核对路径。点 × 后前端可能正常退出，请另查托盘和后台。' }
  if (@($clients | Where-Object { $_.Path -ne $exe }).Count) {
    throw '发现原版、其他副本或不可读路径，请检查单实例冲突'
  }
  [pscustomobject]@{Time=Get-Date; Count=$clients.Count; Path=$exe}
}
if ($CheckOnly) { Confirm-ClientPath; return }
if (Get-LocalClient) { throw '请先保存工作，从托盘退出客户端' }
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
if ([Security.Principal.WindowsPrincipal]::new($identity).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  throw '请使用普通用户终端'
}
if (!(Get-Process explorer -ErrorAction SilentlyContinue | Where-Object SessionId -eq $session)) {
  throw '请先登录 Windows 桌面'
}
$builder = Join-Path $PSScriptRoot '../.agents/skills/honor-frontend/scripts/build.py'
py -3 -I $builder verify --source $Source --out $destPath
if ($LASTEXITCODE -ne 0) { throw 'V4 校验失败' }
$tempDir = [IO.Directory]::CreateTempSubdirectory('HonorConnectLaunch-')
$link = Join-Path $tempDir.FullName 'V4.lnk'
try {
  $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
  $shortcut.TargetPath = $exe
  $shortcut.WorkingDirectory = $destPath
  $shortcut.WindowStyle = 1
  $shortcut.Save()
  if (Get-LocalClient) { throw '已有客户端启动，取消本次启动' }
  Start-Process -FilePath "$env:WINDIR\explorer.exe" -ArgumentList ('"' + $link + '"') -WindowStyle Hidden
  foreach ($seconds in 10,20,15) {
    Start-Sleep -Seconds $seconds
    Confirm-ClientPath
  }
} finally {
  if (Test-Path -LiteralPath $link) { Remove-Item -LiteralPath $link }
  [IO.Directory]::Delete($tempDir.FullName)
}
