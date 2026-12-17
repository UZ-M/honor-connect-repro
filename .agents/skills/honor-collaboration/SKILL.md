---
name: honor-collaboration
description: 排查荣耀平板原生扩展、键鼠共享、分组条件和无线延迟，确认前端、后台和网络分别影响哪些功能。
---

# 原生副屏与键鼠

## 重装后对照

先保存 `./tools/inspect.ps1` 的结果到仓库外。**group9=match 表示命中精简分组 9**，不表示目标功能已经恢复。案例恢复后的组合是 group9=absent、thirdDevice=match 和四个后台指纹匹配。missing-key、other、unreadable 均不能当成 absent。分组决定后台策略，第三方界面标志单独保留。不要将本机条件直接套用到其它电脑。

变更前按下方第 3–5 步核实条件、授权与回退。记录两个后台 PID 和启动时间。退出托盘后检查 Hihonornote、HnTrustCircleService 和 HNOfficeCenter 是否已退出。若都退出，本机实测无需强杀或重启系统。备份单值到仓库外持久目录，写后读回，记录 Registry64、完整路径、名称、类型、原值与时间。只在操作前再次核实类型和值未变时继续。操作后检查 Product 父项仍在、groupid 已缺失、DeviceTypeEx 未改变。

用[前端流程](../honor-frontend/SKILL.md)正常启动已核验的 V4（已统一入口时使用安装目录快捷方式），在普通 PowerShell 中核对进程。

```powershell
Get-CimInstance Win32_Process |
  Where-Object Name -in 'HnTrustCircleService.exe','HNOfficeCenter.exe','HnExScreen.exe','HnVirtualPeripheral.exe' |
  Select-Object Name,ProcessId,ParentProcessId,CreationDate
```

预期信任环 → HnExScreen，OfficeCenter → HnVirtualPeripheral。两条链均要在策略变更后重新加载。如仍有旧后台，先记录，不强制终止，经用户同意再正常重启并重新核对前端路径。若没有权限枚举模块，标为未知，使用功能实测补充。后台进程在待机时也可能存在。未连接时显示设备代码 22 或 VDisplayState 缺失，不能单独证明驱动损坏。

## 功能与条件

同账号、Wi-Fi 和蓝牙开启、设备可发现、无其他共享占用。按 [基线](../honor-baseline/SKILL.md) 只读核对。Windows 无线显示器与荣耀原生扩展分别测试。

1. 在平板智慧互联选择电脑，展开更多，发起电脑投屏至平板 → 扩展。核对独立桌面、窗口跨屏和 HnExScreen 活动。只看到进程可能是待机。断开扩展后单测键鼠共享，确认电脑指针能穿屏并输入。
2. 信任环检查 PadExtension、ConcurrentPadExtension；办公中心检查 superIo、VirtualPeripheralMgr.dll 和 HnVirtualPeripheral。区分未加载与加载后连接失败。先确认两服务都已重载。
3. 只有原生能力确实缺失，四个后台文件均匹配，已核实目标机中国区域回落规则，且原值为 DWORD 9 时，才评估[本机实验](../../../docs/cases.md)。新机、组织受管电脑、规则不明或值已缺失都不直接套用。不要改机型、固件、序列号、DeviceTypeEx 或 NFC 来测试副屏。
4. 如确需复现，先明确系统级影响，取得当前机修改授权，保存工作、结束传输并在仓库外记录原路径、类型、值和时间。用管理员注册表编辑器仅移除 `HKEY_LOCAL_MACHINE\SOFTWARE\HONOR\Product` 下的 groupid 单值，保留父项和其它值，不写 1。按上方流程使两个后台重新加载，只有旧进程仍驻留时才考虑经同意重启。可能影响其它插件。
5. 重测原生扩展、键鼠、剪贴板。无改善或有副作用时，只有该值仍缺失才按本次备份恢复原 DWORD 9，再重载。若有新值先核对，不导入整树。

画面滞后先核对频段、信号和协商速率。相同位置、模式、分辨率、视频下，测双方到网关与电脑到平板，比较暂停后追赶时长。经允许只改电脑频段做对照。网络往返与帧间隔不能代替画面延迟。
