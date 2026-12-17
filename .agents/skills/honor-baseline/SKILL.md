---
name: honor-baseline
description: 换机或更新荣耀互联后先检查 Windows 原版、分组、服务和驱动，定位要复现的模块。
---

# 只读起点

从完整仓库根目录执行。先读 [版本锁](../../../baseline.json) 和 [更新流程](../../../docs/upgrade.md)。确认安装来源、系统版本与用户要求。没有原版时从[荣耀官网](https://www.honor.com/cn/tech/honor-workstation/)选择本机平台，核实签名、发布者和版本，先完成官方安装及账号授权。电脑管家 4IN1 与工作台 3IN1 分开。

1. 用 64 位 PowerShell 7.4+ 执行 `./tools/inspect.ps1`。自定义前端用 `-Source` 传原版目录。后台仍按默认 Program Files 检查，找不到时手动确认。区分 absent、missing-key、unreadable、other。IntelPIE 空数组只表示没有命中案例 ID。
2. 分别记录设备中心、分享、双向复制是否正常。frontend 与 executable 都匹配才构建 V4。profiles 要独立判断。只复现目标缺失的部分。
3. 列表迟到、离线残留、服务管理入口走 [前端](../honor-frontend/SKILL.md)。副屏、键鼠、无线延迟走 [协同](../honor-collaboration/SKILL.md)。多功能一起失效走 [信任环](../honor-trust/SKILL.md)。触控板另走 [NFC](../honor-nfc/SKILL.md)。结束时按 [验收](../honor-acceptance/SKILL.md) 报告。

历史操作记录不授予当前机器修改权。未获授权的系统、驱动、进程和标签操作停在只读诊断，说明影响及回退办法后询问。
