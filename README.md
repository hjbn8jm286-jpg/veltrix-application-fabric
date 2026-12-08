# Application Fabric — FOUNDATIO 0.1.0

Veltrix OS 可组合应用体系 · Phase 0 FUNDAMENTUM + Phase 1 FOUNDATIO 宿主候选。

| 字段 | 值 |
| --- | --- |
| Worktree | `~/Veltrix-Application-Fabric` |
| Branch | `application-fabric-foundatio` |
| Runtime tier | `host-bridge` |
| Native EL0 / QEMU | `BLOCKED`（磁盘约 12Gi、多路 QEMU 与 V-Mail soak 运行中，本轮未启动） |
| production_clearance | `false` |
| live_market | `0` |

## 本轮范围

- 历史需求追溯与 SDK 兼容矩阵（只读盘点，不虚构缺失规格）
- 宿主运行时：Manifest / 权限世代 / 组合 / 布局 / Prisma-like 状态 / 真实数据流
- 两个独立测试应用：Text Browse、Integrity Verify
- 13 步真实验收 + 恶意 Manifest / 循环依赖 / 崩溃隔离对抗

## 快速验收

```bash
cd ~/Veltrix-Application-Fabric
PYTHONDONTWRITEBYTECODE=1 python3 scripts/run_foundatio.py
```

## 红线

不修改 MedCore / Puritas / 其他 Agent 树；不干扰 VTX/V-Mail soak；不擅自合流 VOS 主线；不公网部署。
