---
project: "ha-epson-ef-projector"
type: adr
description: "可选失败字段结转，本地提交以字段版本保护读取开始之后的新写入。版本相等仍接受新读，commit不改变健康，恢复仅补缺失而无通用数值验证。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-state-coordinator-003
status: accepted
title: "保留失败字段并按修订合并"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/coordinator.py:61
  - custom_components/epson_ef/coordinator.py:86
  - custom_components/epson_ef/coordinator.py:118
---

# ADR-003：保留失败字段并按修订合并

## 状态

accepted。保留原ID/status；日期为本轮知识重建日期，不推断原始决策发生时间。


## 1. 背景

快轮和后台诊断在await期间可与实体写入交错，整包替换或原地修改会丢旧有效值或回退新写入。当前合并基于最新快照，记录本地提交版本。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:149`、`custom_components/epson_ef/coordinator.py:203`。

## 2. 决策驱动因素

1. 失败不伪造零值或清空最后已知字段。证据：`custom_components/epson_ef/coordinator.py:65`、`custom_components/epson_ef/api.py:509`。
2. 读取起点之后的成功本地写入不被旧读覆盖；后续新读仍能校准。证据：`custom_components/epson_ef/coordinator.py:75`。
3. 同源监听者一起收到提交，健康和轮询周期仍归HA刷新生命周期。证据：`custom_components/epson_ef/coordinator.py:93`。

## 3. 候选方案

该对照是从当前实现重建，不声称存在已核实历史评选。

|方案|简述|优点|缺点/风险|
|-|-|-|-|
|A|整包替换或失败置空|实现直接|丢失有效旧值，旧读可能覆盖新写|
|B（现行）|复制合并＋字段修订|保留旧字段并保护更晚本地提交，同源通知|不提供设备事务、逐字段TTL或读结果全排序|

B实际入口为 `custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`；A未作为现行发布路径。

## 4. 决策结果

采用B。root及settings/diag字段分别记版本；仅版本<=读取起点时接受，等于仍可新读校准，不能改成严格小于。诊断读发布不递增本地提交版本；复制仅根及两分区。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:107`、`custom_components/epson_ef/coordinator.py:233`。

### 4.1 实施要点

- commit无await，不改变健康或轮询计时；非空settings或diag均置due，包括RGB的diag-only提交，空分区/root-only不触发该条件。证据：`custom_components/epson_ef/coordinator.py:93`、`custom_components/epson_ef/coordinator.py:105`、`custom_components/epson_ef/coordinator.py:146`。
- restore仅判断键不存在，不验证来源、有限性或范围；旧值不等于实时读数。平台数值当前仅float转换，不能泛称已有完整校验。证据：`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/number.py:81`。

## 备注

沿用先前跳过独立评审的决定，未经独立验证。测试与真机结果需查验执行记录；边界见[模块设计](../module_design.md)及[风险](../risk.md)。
