# Honor Connect Repro · V4

在 Windows 上从荣耀官方安装重建一个独立副本，保留新版设备中心，补上设备状态刷新，隐藏旧副本新增的「服务管理」入口。前端基线 **v4.3.2** 对应荣耀 **5.5.1.104(SP2) C233 x64**。

## 使用目的与合规风险提示

本项目由用户独立维护，仅用于学习和研究如何复现、排查和解决个人电脑上的设备发现异常、窗口闪白等问题，不以营利为目的。分享代码和实测记录，是为了方便交流排查思路、验证解决方案。

本项目与荣耀官方无隶属关系，也不代表荣耀官方。荣耀软件及相关商标的权利归各自权利人所有。本项目不提供荣耀软件的商业授权。如有商用、产品集成或商业合作需求，请直接联系荣耀官方，确认许可范围并取得所需授权。

本仓库不分发荣耀官方安装包或修改后的客户端。为解决上述问题，构建脚本会在本地副本中调整设备列表刷新和窗口显示逻辑，保留官方可执行文件（EXE）原样。**仅构建副本时，原安装目录保持不变。** 若选择[统一默认入口](docs/default-entry.md)，工具会先备份再替换安装目录中的前端资源文件 `app.asar`，影响本机共用该安装的所有用户。

请自行从官方渠道获取软件，使用前核对适用法律和软件许可协议，仅在有权操作的设备及授权范围内进行测试。学习研究用途不等于已获得修改或再分发软件的许可。测试可能导致功能异常或与后续更新不兼容，请先备份重要数据并了解[回退步骤](docs/default-entry.md)。

## 版本与功能

**v4.3.2** 在 Windows 普通主窗口获得焦点后，点 × 直接隐藏窗口。托盘唤醒沿用官方 show() 和 focus()，避免 v4.3.1 的任务栏缩放动画。重开复用当前页面，前端继续占用内存。保存工作后右键托盘退出，才能完全关闭。冷启动尝试等设备卡片完成布局再淡入，未登录和无设备时有超时兜底。支持[统一默认入口与还原](docs/default-entry.md)，覆盖桌面、登录自启、开始菜单和托盘。路径检查期间请保持主窗口打开或最小化。验收时区分热恢复与完全退出后冷启动。仅试用副本时使用下方启动脚本。统一入口后使用普通快捷方式。

**v4.1.0** 保留桌面启动、重装后分组检查与界面往返验收。前端只加入设备补查，与此前通过离线重连测试的 V3 归档完全一致。旧副本进入键鼠共享详情后可能覆盖设备列表，本版移除了触发该问题的新增入口，保留原生后台服务。

**先看目标，再决定改哪一层。** 如果只想要 V4，完成快速开始即可。副屏、驱动和 NFC 都是独立的可选实验。独立构建不改驱动、固件、服务开关和启动项。统一入口会备份替换安装资源并创建当前用户快捷方式。键鼠共享可从平板发起。

## 稳定版 v4.3.2

[版本记录和复现检查](docs/v4.3.2.md)列出官方输入、构建结果与实机范围。下载源码包后先检查隐藏目录是否完整。若要复现当前整套环境，还需单独核对[协同后台](.agents/skills/honor-collaboration/SKILL.md)，再验收默认入口。

## 已经安装过的电脑

先在仓库根目录运行 `./tools/default-entry.ps1 Status`。Archive=v4.3.2 表示已部署，直接按[统一入口验收](docs/default-entry.md)核对，跳过下方原版构建。v4.1.0、v4.3.0 和 v4.3.1 可使用已核验的原始备份升级。若是其他未知版本，请先检查升级指南。

## 从官网下载到运行

1. 打开[荣耀超级工作台官网](https://www.honor.com/cn/tech/honor-workstation/)，按电脑类型选对应 Windows 下载。解压，检查安装程序属性中的数字签名和发布者，正常安装，完成账号登录与授权。先在原版测试。官网可能更新，**当前下载不保证仍匹配**。没有匹配原版时只做诊断，见 [更新与回退](docs/upgrade.md)。
2. 下载或克隆完整仓库，保留隐藏的 .agents 目录。安装 Python 3.12 或更高版本（实测 3.13）、Node.js 24 和 64 位 PowerShell 7.4+。不需要 npm install、ADB、DSH 或管理员权限来构建。请在仓库根目录的普通 PowerShell 中逐段运行。
3. 先检查。默认原版路径为 C:\Program Files\Hihonornote。自定义目录见 [前端 Skill](.agents/skills/honor-frontend/SKILL.md)。

```powershell
./tools/inspect.ps1
$builder = '.agents/skills/honor-frontend/scripts/build.py'
$dest = Join-Path $env:LOCALAPPDATA 'HonorConnectLab/v4.3.2'
py -3 -I $builder check
if ($LASTEXITCODE) { throw '原版或环境不匹配，请停止并查阅升级指南' }
```

4. 构建并验证。输出目录若已存在，跳过构建只校验。失败时不要启动该副本。

```powershell
if (!(Test-Path -LiteralPath $dest)) {
    py -3 -I $builder build --out $dest
    if ($LASTEXITCODE) { throw '构建失败' }
}
py -3 -I $builder verify --out $dest
if ($LASTEXITCODE) { throw '验证失败' }
```

5. 保存笔记、断开投屏并结束传输，从托盘完全退出原客户端。副本与原版共享账号和用户设置，有单实例限制。**若目标是整套恢复**，先按[后台复核](.agents/skills/honor-collaboration/SKILL.md)检查策略和后台是否退出。仅复现前端可直接继续。不要修改默认入口。

```powershell
./tools/launch-v4.ps1 -Dest $dest
```

6. 上条命令结束后，另开一次普通 PowerShell 7 调用，在仓库根目录执行 `./tools/launch-v4.ps1 -CheckOnly`。自定义目录请再次传入 `-Dest`。此参数只检查路径。原有快捷方式可能仍指向官方客户端。切换页面、重开或更新后都应复核实际路径，再按[验收表](docs/test-plan.md)测试。

**独立试用回退**时从托盘退出副本，打开官方原版。客户端副本不能撤销另行执行的系统操作，按对应模块分别回退。

## 可选的默认入口

先读[影响范围、备份、验收与回退](docs/default-entry.md)。仅适用默认路径和锁定版本。保存工作并从托盘退出后，在普通 PowerShell 中执行 `./tools/default-entry.ps1 Install`，按提示确认 UAC。恢复原版使用 `./tools/default-entry.ps1 Restore`。

## 按任务选择 Skill

在支持仓库 Skill 的 Codex 中打开项目，可直接说「用 $honor-baseline 只读检查，按我的目标给出下一步」。其他工具可直接打开下表中的 SKILL.md，在仓库根目录照做。无需将这些文件安装进全局目录。

| 模块 | 用途 |
|---|---|
| [honor-baseline](.agents/skills/honor-baseline/SKILL.md) | 换机、恢复前检查并选择模块 |
| [honor-frontend](.agents/skills/honor-frontend/SKILL.md) | v4.3.2 构建、列表补查、窗口复用和桌面启动 |
| [honor-collaboration](.agents/skills/honor-collaboration/SKILL.md) | 原生副屏、键鼠、策略与频段 |
| [honor-trust](.agents/skills/honor-trust/SKILL.md) | 信任环、剪贴板和 [Intel PIE 案例](docs/intel-pie.md) |
| [honor-nfc](.agents/skills/honor-nfc/SKILL.md) | [触控板与一碰投屏](docs/nfc.md)，只生成数据 |
| [honor-acceptance](.agents/skills/honor-acceptance/SKILL.md) | 双路投屏、重连、休眠与复测 |

## 已验证与未验证

[实机记录](docs/cases.md) 来自一台 Xiaomi Book Pro 14、荣耀 Magic8 Pro 与 MagicPad3 Pro 13.3。旧 V4 的普通往返曾通过，进入键鼠详情后再返回失败。V3 已验证离线上线补查。双路、休眠等有些测试早于 V4，不等同于 V4 全量回归。未承诺其它机型、跨设备文件管理、独立无投屏传图、所有开关持久性或长期无故障。

## 发布与隐私

只发布本仓库的受控文件。不要上传安装包、app.asar、厂商程序、硬件备份、标识摘要、原始日志、截图、转储、二维码或用户资料。公开问题只需版本、功能、脱敏时间差和预期/实际结果。没有内置遥测、远程上传或计划任务。版本指纹见 [baseline.json](baseline.json)。
