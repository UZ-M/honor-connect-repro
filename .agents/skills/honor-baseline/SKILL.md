---
name: honor-baseline
description: 换机或更新荣耀互联后先检查 Windows 原版、分组、服务和驱动，定位要复现的模块。
---

# 先区分前端构建与整套恢复

先运行 `./tools/default-entry.ps1 Status` 和 `./tools/inspect.ps1`。如 installedV4=match、executable=match 且 Archive=v4.3.2，本机已采用[统一入口](../../../docs/default-entry.md)，frontend=changed 是预期结果。跳过从已修改目录构建及独立副本路径检查，直接核对安装目录摘要、备份、三个入口和后台。若为 v4.3.1 等已知旧版，先核实 BackupVerified=True，按[升级步骤](../../../docs/v4.3.2.md)构建新目录。更新后若版本未知，停止自动切换。

用户说“恢复之前稳定版本”“全功能复现”或“卸载后重装”时，默认执行下列完整检查。明确只要前端时可跳过后台调整。记录各模块继承、已验证、失败、未测和不适用。构建通过只代表文件符合基线。

1. 记录原版、后台、驱动和策略的初始状态。重装后登录，待后台安装完成再取第二份快照。对照卸载前记录。无历史证据的项目不得标为恢复。
2. 验证官方版本及文件，构建独立副本，保留原版。检查 [协同](../honor-collaboration/SKILL.md) 中的后台策略，核对条件及授权，再决定是否调整。不要因文件相同跳过这一步。
3. 按[前端](../honor-frontend/SKILL.md)启动指定副本，检查两个后台均已重新加载。优先分别验证原生副屏和键鼠，再测菜单往返及重连。若不满足条件，报告阻塞及其影响，继续能独立验证的部分。
4. [信任环](../honor-trust/SKILL.md)检查剪贴板、占用和网络。Intel PIE 与 [NFC](../honor-nfc/SKILL.md) 先核对保留状态，不自动更新驱动或写标签。按[验收表](../../../docs/test-plan.md)报告，辅助操作及欠缺证据单列。

## 只读起点

从完整仓库根目录执行。先读 [版本锁](../../../baseline.json) 和 [更新流程](../../../docs/upgrade.md)。确认安装来源、系统版本与用户要求。没有原版时从[荣耀官网](https://www.honor.com/cn/tech/honor-workstation/)选择本机平台，核实签名、发布者和版本，先完成官方安装及账号授权。电脑管家 4IN1 与工作台 3IN1 分开。

1. 用 64 位 PowerShell 7.4+ 执行 `./tools/inspect.ps1`。自定义前端用 `-Source` 传原版目录。后台仍按默认 Program Files 检查，找不到时手动确认。区分 absent、missing-key、unreadable、other。IntelPIE 空数组只表示没有命中案例 ID。
2. 分别记录设备中心、分享、双向复制是否正常。frontend 与 executable 都匹配才构建 V4。profiles 要独立判断。只复现目标缺失的部分。
3. 列表迟到、离线残留、隐藏额外服务管理入口走 [前端](../honor-frontend/SKILL.md)。副屏、键鼠、无线延迟走 [协同](../honor-collaboration/SKILL.md)。多功能一起失效走 [信任环](../honor-trust/SKILL.md)。触控板另走 [NFC](../honor-nfc/SKILL.md)。结束时按 [验收](../honor-acceptance/SKILL.md) 报告。

历史操作记录不授予当前机器修改权。未获授权的系统、驱动、进程和标签操作停在只读诊断，说明影响及回退办法后询问。
