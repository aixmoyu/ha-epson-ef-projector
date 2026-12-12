---
project: ha-epson-ef-projector
type: adr
id: ADR-entry-core-001
description: "Store持久化identity/serial，ConfigEntry保存连接参数及去重unique_id。发现serial先迁移本项registry再保存身份，冲突可重试但不是事务。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
status: accepted
title: "稳定身份独立于可变连接地址"
date: 2026-12-12
date_kind: reconstruction
code_refs:
- custom_components/epson_ef/__init__.py:81
- custom_components/epson_ef/__init__.py:129
- tests/system/test_identity.py:56
---

# ADR-001: 稳定身份独立于可变连接地址

## 状态

accepted，保留原编号和状态；日期为本次重建日期，不声称已核实原始决策时间或历史方案评选。

## 1. 背景

设备地址可能变化，长期实体标识不能每次随当前host:port改变。当前Store固定首次地址或serial，发现serial后迁移原始前缀，不丢失跨多次地址变化的旧身份。证据：`custom_components/epson_ef/__init__.py:84`、`custom_components/epson_ef/__init__.py:102`、`custom_components/epson_ef/__init__.py:109`。

约束：setup可沿用已知serial，重配已知身份则要求读出相同serial；Store元数据独立不表示ConfigEntry.unique_id不更新。证据：`custom_components/epson_ef/__init__.py:101`、`custom_components/epson_ef/__init__.py:115`、`custom_components/epson_ef/config_flow.py:102`。

## 2. 决策驱动因素

1. 地址变更后的实体/设备标识连续性；`custom_components/epson_ef/__init__.py:119`。
2. serial去重和不同设备拒绝；`custom_components/epson_ef/__init__.py:97`、`custom_components/epson_ef/__init__.py:104`。
3. 冲突不提前保存新身份，可从旧前缀重试；`custom_components/epson_ef/__init__.py:109`、`tests/system/test_identity.py:56`。

## 3. 候选方案

下表为当前代码约束的恢复分析，不冒充历史会议记录。

|方案|优点|代价/风险|
|-|-|-|
|A（现行）：Store稳定身份＋serial去重＋registry迁移|连接位置与长期身份分离，已有条目可连续|Store/entry/registry顺序更新，部分成功不回滚|
|B：每次当前host:port作为身份|实现简单|地址变更导致标识变化，不同地址别名难去重|

## 4. 决策结果

当前采用A；实体/设备迁移成功后才Store保存、再更新unique_id。ValueError冲突会使返回False而非逆向撤销成功项；移除冲突后重试有真实HA测试定义。证据：`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:129`、`tests/system/test_identity.py:56`。

### 4.1 实施要点

- 读expected优先Store.serial，发现不同设备拒绝；`custom_components/epson_ef/__init__.py:94`。
- 原始prefix来自Store.identity，不由最新地址重建；`custom_components/epson_ef/__init__.py:102`。
- setup资源补偿不回滚身份写入或registry迁移；`custom_components/epson_ef/__init__.py:305`。

## 备注

见[身份原则](../guidelines/principle-entry-core-002-identity-outside-entry.md)、[模块风险](../risk.md)。测试结果与独立评审状态分别以执行记录和元数据为准。
