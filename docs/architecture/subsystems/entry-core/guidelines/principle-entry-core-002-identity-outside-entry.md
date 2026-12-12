---
project: ha-epson-ef-projector
type: development-principle
id: principle-entry-core-002
description: "Store保存identity/serial，连接地址与选项保存在ConfigEntry，发现serial后同时维护去重unique_id。注册表迁移成功才保存新Store身份，但顺序更新不是跨对象事务。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
principle_scope: module
principle_category: 架构
---

# 稳定身份与可变连接参数分工

## 原则详细描述

无serial时首次host:port固定为Store.identity，后续地址变化仍复用；发现serial后从保存旧前缀迁移本项实体/设备，再保存serial/identity并更新ConfigEntry.unique_id。所谓身份元数据独立保存不表示ConfigEntry永远不变。证据：`custom_components/epson_ef/__init__.py:92`、`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:119`。

## 为什么要这样

当前地址可能已历经多次更改，不能用新地址代替原始身份前缀。冲突不保存新Store身份，使后续仍能从旧前缀重试剩余项；但之前成功迁移不回滚，Store/entry后续失败也无事务恢复。证据：`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:129`、`tests/system/test_identity.py:56`。

## 适用范围

身份helper、重配和注册表演进；不把host:port回退称为可靠的跨地址设备去重。证据：`custom_components/epson_ef/__init__.py:46`、`custom_components/epson_ef/__init__.py:122`。

## 规则

- expected优先Store.serial再取无冒号entry.unique_id；`custom_components/epson_ef/__init__.py:94`。
- 迁移仅本项旧前缀，设备保留其他identifiers；冲突记失败但继续；`custom_components/epson_ef/__init__.py:138`、`custom_components/epson_ef/__init__.py:162`。
- 先registry，再Store，再entry.unique_id；不得提前保存新identity掩盖冲突；`custom_components/epson_ef/__init__.py:109`。

## 反模式 / 禁止项

根据“元数据不存ConfigEntry”的docstring删除实际unique_id更新；把注册表顺序修改称为原子事务；用当前地址覆盖最初固定前缀。反证分支：`custom_components/epson_ef/__init__.py:84`、`custom_components/epson_ef/__init__.py:115`、`custom_components/epson_ef/__init__.py:119`。

## 修改检查清单

- [ ] 地址身份→serial迁移、device/entity标识和Store一致；`tests/system/test_identity.py:14`。
- [ ] 冲突不写新前缀、移除冲突后重试、无serial多地址保留初始身份；`tests/system/test_identity.py:56`、`tests/system/test_identity.py:100`。
