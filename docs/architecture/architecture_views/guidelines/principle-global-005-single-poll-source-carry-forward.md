---
project: ha-epson-ef-projector
type: development-principle
description: "可读快照由协调器复制、合并与发布，字段修订隔离旧读覆盖。后台诊断有预算和停批保护，但不保证固件服务响应上界。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-global-005
principle_scope: global
principle_category: architecture
---

# 统一发布可读状态并隔离可选诊断

## 原则详细描述

可读快照由协调器复制、合并与发布，字段修订隔离旧读覆盖。后台诊断有预算和停批保护，但不保证固件服务响应上界。

## 为什么要这样

同一设置由多个实体与后台读取共享；客户端超时不能释放固件 Binder 的 cmdlock。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/api.py:285`。

## 适用范围

协调器、可读实体和可选读取；raw 服务是旁路。

## 规则

- 写成功使用 async_commit_state 发布，不改变轮询健康；恢复只填缺失项。证据：`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/coordinator.py:118`。
- 后台读取按预算和游标推进，代际失效后不发布；超时/不可达停批，成功前台探活恢复准入。证据：`custom_components/epson_ef/coordinator.py:184`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:509`。
- 正常卸载和受保护的setup后段失败先停止拥有的任务，再关闭API；协调器构造在该保护区外，清理也不等于注册表事务回滚。证据：`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:329`。

## 反模式 / 禁止项

原地修改共享字典、把旧缓存称为实时值，或把 task 解耦等同设备端并行与物理取消。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/const.py:377`。

## 修改检查清单

- [ ] 检查仅诊断字段提交、重复任务、停止/换代保护及写读交错；硬件锁等待另行验收。证据：`tests/unit/test_coordinator_conditions.py:1`、`tests/unit/test_review_fixes.py:1`。
