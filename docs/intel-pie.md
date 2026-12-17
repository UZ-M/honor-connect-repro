# Intel PIE 阻塞案例与判定条件

> 本页记录剪贴板等多项业务同时失效时的处理。若能发现电脑，但投屏报 `401021` 并反复建组失败，请看[同一台电脑后续的无线驱动对照](wifi-direct.md)。两次实验目标不同。

## 适用范围

这台机器使用 Intel AX211。实际调整的是 **Intel PROSet 无线 WiFi 软件扩展**，没有更换物理网卡驱动。即使也是 AX211，只要下面的证据不齐，就保留现状。已正常的电脑不做预防性升级。第三方网络设备或另一个硬件 ID 不能套用该包。

| 判定 | 本次观察 | 不符合时 |
|---|---|---|
| 用户现象 | 设备发现和双向剪贴板等同时失败，有时伴随投屏误占用 | 只有卡片空先查前端，只有拖窗慢先看无线 |
| 进程证据 | 同一信任环实例有持续 IPC 失败、等待线程增加 | 启动时偶发失败或单次剪贴板错误不足以判断 |
| 锁和栈 | 两次独立现场均指向同一卸载路径 | 未获授权或无栈则保留为假设 |
| 在线设备 | 软件组件硬件 ID 为 `SWC\VID_8086&PID_PIE&SID_0001`，原版本 24.1000.0.1 | 不匹配、多个实例或已是其它版本，先重新评估 |
| 可回退 | 能确认原包、备份、签名和维护窗口 | 无备份或用户正共享就停止 |

## 为什么怀疑此组件

获准后，使用微软签名的 DbgEng 非侵入方式检查信任环，不挂起、不保存包含个人数据的完整转储。相隔 16 秒的两个快照中，加载器锁持有者相同，调用路径稳定。

```text
FreeLibrary → LdrUnloadDll → LdrpProcessDetachNode
  → MurocApi → Intel_PIE_SDK_Common → SleepConditionVariableSRW
```

同期 LdrpDrainWorkQueue 相关栈从 143 增至 145。另一次故障也看到相同路径。说明卸载时等待可能阻碍其它线程初始化或退出。导出符号不足以确定具体内部函数及等待对象，未证明闭环死锁。如果新版出现其它栈，要重新查因。

## 只读核对

先运行 `./tools/inspect.ps1`。如需精确定位，在本机 64 位 PowerShell 运行下列命令。不要上传实例路径。

```powershell
$hw = 'SWC\VID_8086&PID_PIE&SID_0001'
$dev = @(Get-PnpDevice -PresentOnly -Class SoftwareComponent | Where-Object {
    (Get-PnpDeviceProperty -InstanceId $_.InstanceId -KeyName DEVPKEY_Device_HardwareIds).Data -contains $hw
})
if ($dev.Count -ne 1) { throw '未唯一匹配在线软件组件' }
foreach ($key in 'DEVPKEY_Device_DriverVersion','DEVPKEY_Device_DriverInfPath') {
    Get-PnpDeviceProperty -InstanceId $dev[0].InstanceId -KeyName $key | Select-Object KeyName,Data
}
```

旧包留在系统时 Win32_PnPSignedDriver 曾继续显示旧记录。以在线实例的版本、状态和实际加载的 DLL 交叉验证。不要复用别人的 oem 编号、进程号或线程号。

## 当时的处理

本次对照选用 [Microsoft Update Catalog 条目](https://www.catalog.update.microsoft.com/ScopedViewInline.aspx?updateid=77241918-e5df-43a3-8163-3b46d00e7fa2)，版本 24.1070.0.1。历史 CAB SHA-256 为 `baffa0cf73671d54a7131267b5c2cf0b1c140e712cbfc1d3ec440599b526c0e9`。该条目并非对以后版本的建议。优先核实 OEM 当前支持范围。不得仅据相同型号或摘要安装。

1. 取得明确授权，在无共享时备份。记录在线 INF，用管理员终端执行 `pnputil /export-driver <本机原oem编号.inf> <独立备份目录>`，核实原 INF、CAT 和二进制均完整，保存哈希清单。尖括号为占位符。备份留在仓库外。
2. 从微软或 OEM 取得候选，逐项核实操作系统、架构、硬件 ID、INF 版本和目录签名。校验下载摘要以及 CAT、DLL 有效签名。无法确认时停止。
3. 只安装匹配的 PieComponent.inf。历史命令为 `pnputil /add-driver "<已核验目录>\PieComponent.inf" /install`。不递归安装，不删除无线网卡驱动。可能短时中断网络。返回 3010 或系统要求重启时和用户约定窗口，不自动重启。
4. 再确认在线实例实际选中的驱动。若未选中，停止，不强制覆盖。用户允许后让受影响的客户端重新加载；必要时正常重启。在模块查看器中核对信任环加载的 Intel_PIE_SDK_Common.dll。回归设备发现、双向复制和连续断开重连。
5. 新增断网、共享异常或性能明显回退时，先确认仍是同一在线软件组件。优先在设备管理器该组件的驱动属性回退；不可用时经确认使用“从磁盘安装”选择已验证的原软件组件 INF。不可确认就停在备份核验，不强删当前驱动。复查在线版本、WLAN 和协同。

升级后短期测试通过，但原版前端仍会漏刷新。没有证据证明该版本永久修复所有问题。命令语义见 [微软 PnPUtil 文档](https://learn.microsoft.com/zh-cn/windows-hardware/drivers/devtest/pnputil-command-syntax)。
