# 统一桌面、登录自启和托盘入口

适用于本仓库锁定的 Windows x64 默认安装及 v4.3.2 前端。仅需独立副本时跳过。设置会影响这台电脑共用该安装的所有用户，桌面快捷方式只属于当前用户。官方更新、修复或重装可能替换资源。确认有权修改本机安装，使用同一管理员账户的普通桌面会话，不能混用另一账户的副本。

## 切换

1. 在仓库根目录的普通 PowerShell 7.4+ 运行 `./tools/default-entry.ps1 Status`。若 Archive 为 official，先按 [README](../README.md) 构建默认目录副本，确认能运行且设备中心正常。若为 v4.1.0、v4.3.0 或 v4.3.1，需 BackupVerified=True，构建器将从已核验的官方备份读取归档，其余文件仍与安装目录比对。v4.3.2 已部署时无需重复安装。若为 unknown，停止并按[更新流程](upgrade.md)核对。
2. 保存笔记，结束共享，从托盘退出客户端。检查 InstalledProcesses 和 OtherProcesses 均为 0。通知、笔记或托盘可能拉起新窗口，不强制结束进程。确认接受安装目录资源替换和创建桌面快捷方式。
3. 执行 `./tools/default-entry.ps1 Install`。需要时在 Windows UAC 核对管理员请求。主脚本使用普通用户权限，只有 [归档切换脚本](../tools/switch-archive.ps1) 请求提升。不要单独运行提升脚本。未验证来源的仓库脚本不得提权。
4. 核对 Archive=v4.3.2、BackupVerified=True、Desktop=match、Startup=missing、OfficeBoot=1。OfficeBoot 是原生托盘启动标志，本工具只读。若为 0，先检查官方应用内的开机启动设置。若链接创建中断，先用 Status 核对现状，修正后重试 Install。不会覆盖已有的同名非受管链接。

安装时核验官方 EXE 签名、EXE 和归档哈希、独立副本。原归档备份到 `%ProgramFiles%\HonorConnectRepro-5.5.1.104-631bd0de.asar.bak`，保留在本机。仅原子替换 `%ProgramFiles%\Hihonornote\resources\app.asar`，不改 EXE、卸载信息、后台服务或自动更新。仅在当前用户桌面新增「荣耀互联 V4」快捷方式，指向安装目录。链接指纹记录在 `%LOCALAPPDATA%\HonorConnectLab\default-links-v4.1.0.json`。旧版若显示 Startup=match，先核对 shell:startup 中该链接的目标及 SHA256 与记录中的 Startup 一致，再将该链接备份至启动目录外并移出。无参数启动会主动打开设备中心。保留官方托盘自启，不改其他启动项。

## 验收

登录后先检查托盘出现且主窗口未弹出。从桌面或托盘手动打开后执行 `./tools/default-entry.ps1 Status`。窗口保持打开，安装目录进程应存在，OtherProcesses 应为 0。同时检查设备中心和两端卡片。统一入口不使用独立副本脚本的 -CheckOnly。主窗口点 × 再从托盘打开，确认主 PID 和窗口不变。退出托盘后重开应有新 PID。必要时用下列命令记录启动来源。

```powershell
Get-CimInstance Win32_Process -Filter "Name='Hihonornote.exe'" |
  Select-Object ProcessId,ParentProcessId,CreationDate,ExecutablePath
Get-CimInstance Win32_StartupCommand |
  Where-Object Name -eq '荣耀互联 V4' | Select-Object Name,Location
```

历史版本的桌面、托盘和手动执行登录启动快捷方式均曾启动相同归档，托盘重开的父进程为 HNOfficeCenter。旧版点 × 后前端退出，重开曾有白闪。v4.3.2 复核了桌面冷启动和托盘热恢复。点 × 后主窗口隐藏且未最小化，双击托盘应直接恢复原页面，无任务栏缩放动画。启动项已登记不等于已验证登录自启，请在下一次正常登录后单独记录。

## 回退和更新

保存工作、结束共享并从托盘退出，在仓库根目录运行 `./tools/default-entry.ps1 Restore`，确认 Archive=official。仅还原同版本已校验的备份，移除本工具新建且指纹未变的链接，保留备份。若 Windows 改写了快捷方式，核对目标后再手动处理。系统分组、NFC 和驱动不受该操作影响。

计划升级前优先还原，便于重新建立原版基线。自动更新后若出现 unknown，不要用旧备份强行覆盖。若更新已恢复成匹配的官方版，重新校验副本再决定是否安装。构建器仅接受匹配的官方归档或锁定版本对应的原版备份，不能把修改后的归档当作原版。严禁上传本机备份、程序文件、链接或用户日志。
