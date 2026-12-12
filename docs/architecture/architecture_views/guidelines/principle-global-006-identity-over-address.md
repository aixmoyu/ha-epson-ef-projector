---
project: ha-epson-ef-projector
type: development-principle
description: "可得序列号用于去重和重配核对，无序列号时固定初始身份前缀。注册表迁移完成后才保存新身份，但迁移不是跨资源事务。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-global-006
principle_scope: global
principle_category: architecture
---

# 设备身份优先于可变地址

## 原则详细描述

可得序列号用于去重和重配核对，无序列号时固定初始身份前缀。注册表迁移完成后才保存新身份，但迁移不是跨资源事务。

## 为什么要这样

地址会变化，设备与实体标识应尽量保持稳定；不同设备不能因重配被静默替换。证据：`custom_components/epson_ef/__init__.py:81`、`custom_components/epson_ef/config_flow.py:80`。

## 适用范围

配置流、装配根、HA 注册表和实体身份。

## 规则

- 已知序列号重配前核对设备，不可确认或不一致时失败。证据：`custom_components/epson_ef/config_flow.py:80`。
- 迁移使用持久旧前缀，只更新本配置项；冲突不提前保存身份，已成功更新的注册表项也不会回滚。证据：`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:129`。
- 公共实体用 base_id 生成 unique_id 和设备标识，地址本身不是永久身份保证。证据：`custom_components/epson_ef/entity.py:22`、`custom_components/epson_ef/__init__.py:119`。

## 反模式 / 禁止项

随地址改变新建所有实体，或在迁移冲突时提前保存完成身份并声称已原子完成。证据：`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:129`。

## 修改检查清单

- [ ] 检查地址变化、重复配置、部分冲突和重试；真实 HA 注册表测试与离线 helper 测试分层执行。证据：`tests/system/test_identity.py:1`、`tests/unit/test_review_fixes.py:1`。
