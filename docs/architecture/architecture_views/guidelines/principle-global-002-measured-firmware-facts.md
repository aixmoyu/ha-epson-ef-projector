---
project: ha-epson-ef-projector
type: development-principle
description: "命令接收、状态读回与物理效果分别判断。常量注释保留已推翻结论，单机样本不能推广为所有固件保证。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-global-002
principle_scope: global
principle_category: architecture
---

# 固件能力按实测证据暴露

## 原则详细描述

命令接收、状态读回与物理效果分别判断。常量注释保留已推翻结论，单机样本不能推广为所有固件保证。

## 为什么要这样

HB71 曾出现 Android 已醒而引擎尚不可读；焦点步长也不能按固定次数换算。证据：`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/const.py:186`、`tests/fixtures/hb71_wake_timing.json:1`。

## 适用范围

固件语义、实体曝光、独立模型和真机工具。

## 规则

- 先读相关常量注释，不因命令名或 SUCCESS 就暴露危险校准、重置或未确认映射。证据：`custom_components/epson_ef/const.py:89`、`custom_components/epson_ef/__init__.py:188`。
- 模型认证/载荷使用冻结 App/设备证据；注入速度、延迟与丢 ACK 不是通用物理模型。证据：`tests/fixtures/pjctl_contract.json:2`、`tests/fixtures/pjctl_contract.json:24`。

## 反模式 / 禁止项

删除被推翻的测量、由生产常量生成测试预期，或用通知 ACK 证明界面和机械效果。证据：`custom_components/epson_ef/const.py:186`、`tests/support/projector.py:1`、`tools/verify_full.py:77`。

## 修改检查清单

- [ ] 核对命令、值域、读回和故障边界；记录样本适用范围，未知语义继续明确待确认。证据：`custom_components/epson_ef/const.py:89`、`tests/fixtures/pjctl_contract.json:24`。
