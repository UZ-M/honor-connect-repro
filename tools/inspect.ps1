#requires -Version 7.4
param([string]$Source="$env:ProgramFiles\Hihonornote")
$ErrorActionPreference='Stop'
if(![Environment]::Is64BitProcess -or !$IsWindows){throw 'Use 64-bit PowerShell on Windows'}
$lock=Get-Content "$PSScriptRoot/../baseline.json" -Raw|ConvertFrom-Json -AsHashtable
function Compare-BaselineFile($path,$expected){
 try{
  if(!(Test-Path -LiteralPath $path -PathType Leaf)){return 'missing'}
  if((Get-FileHash -LiteralPath $path).Hash -eq $expected){return 'match'}
  return 'changed'
 }catch{return 'unreadable'}
}
function Get-PolicyFlag($key,$name,$expected,$kind){
 try{
  $r=Get-Item -LiteralPath "HKLM:\SOFTWARE\HONOR\$key"
  if($name -notin $r.GetValueNames()){return 'absent'}
  if($r.GetValueKind($name).ToString() -ne $kind){return 'other-type'}
  if($r.GetValue($name) -eq $expected){return 'match'}
  return 'other'
 }catch [System.Management.Automation.ItemNotFoundException]{return 'missing-key'}
 catch{return 'unreadable'}
}
$result=[ordered]@{
 frontend=Compare-BaselineFile "$Source/resources/app.asar" $lock.app_asar
 installedV4=Compare-BaselineFile "$Source/resources/app.asar" $lock.v4_asar
 executable=Compare-BaselineFile "$Source/Hihonornote.exe" $lock.exe
 group9=Get-PolicyFlag Product groupid 9 DWord
 thirdDevice=Get-PolicyFlag BIOS DeviceTypeEx ThirdDevice String
}
foreach($k in $lock.profiles.Keys){
 $result[$k]=Compare-BaselineFile "$env:ProgramFiles/HONOR/$k" $lock.profiles[$k]
}
foreach($name in 'HnTrustCircleService','HNOfficeCenter','HnExScreen','HnMirror'){
 $processes=@(Get-Process -Name $name -ErrorAction SilentlyContinue)
 $result[$name]=@($processes|ForEach-Object {[ordered]@{threads=$_.Threads.Count;handles=$_.Handles}})
}
try{
 $result.IntelPIE=@(foreach($dev in (Get-PnpDevice -PresentOnly -Class SoftwareComponent)){
  $ids=(Get-PnpDeviceProperty -InstanceId $dev.InstanceId -KeyName DEVPKEY_Device_HardwareIds).Data
  if($ids -contains 'SWC\VID_8086&PID_PIE&SID_0001'){
   [ordered]@{status=$dev.Status;version=[string](Get-PnpDeviceProperty -InstanceId $dev.InstanceId -KeyName DEVPKEY_Device_DriverVersion).Data}
  }
 })
}catch{$result.IntelPIE='unknown'}
$result | ConvertTo-Json -Depth 5
