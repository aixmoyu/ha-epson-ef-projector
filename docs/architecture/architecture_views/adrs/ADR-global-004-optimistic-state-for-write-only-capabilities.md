---
project: ha-epson-ef-projector
type: adr
description: "选择 A：无读实体维护受限的本地恢复状态；可读设置只通过 async_restore_setting 补缺失值，成功写入统一提交。 开关只认 on/off，模式只认已声明选项；部分数值恢复仅 float 转换，不能泛称有限性和范围均已校验。静音恢复只接受 bool，媒体实体本身未整体声明 assumed_state。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-global-004
status: accepted
title: "无读通路能力使用明确的假定恢复状态"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/switch.py:126
  - custom_components/epson_ef/switch.py:137
  - custom_components/epson_ef/select.py:114
  - custom_components/epson_ef/number.py:322
  - custom_components/epson_ef/media_player.py:68
  - custom_components/epson_ef/coordinator.py:118
---

# ADR-004: 无读通路能力使用明确的假定恢复状态

## 状态

accepted。日期为本次代码重建日期；方案比较是依据当前约束的分析，不声称存在已核实的历史评选会议。

## 1. 背景

氛围灯和测试图案无可靠状态读通路，不能用成功 ACK 当作当前设备读回。可读设置则应由协调器共享快照。 证据：`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/select.py:114`、`custom_components/epson_ef/number.py:322`、`custom_components/epson_ef/media_player.py:68`、`custom_components/epson_ef/coordinator.py:118`。

## 2. 决策驱动因素

未知保留未知；成功写入后再更新；恢复值与实时值分别处理。 证据：`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/select.py:114`、`custom_components/epson_ef/number.py:322`、`custom_components/epson_ef/media_player.py:68`、`custom_components/epson_ef/coordinator.py:118`。

## 3. 候选方案

|方案|优点|代价与风险|
|-|-|-|
|A：RestoreEntity + assumed_state，写成功后更新|当前无读实体可恢复最后已知值，且表达假定状态|设备外部修改不能自动校准；恢复校验按具体实体实现|
|B：伪造默认实时值或始终不可用|无需管理可恢复属性|默认值会误导，或丢失已知控制结果；未采用|

## 4. 决策结果

选择 A：无读实体维护受限的本地恢复状态；可读设置只通过 async_restore_setting 补缺失值，成功写入统一提交。 证据：`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/select.py:114`、`custom_components/epson_ef/number.py:322`、`custom_components/epson_ef/media_player.py:68`、`custom_components/epson_ef/coordinator.py:118`。

### 4.1 实施要点

开关只认 on/off，模式只认已声明选项；部分数值恢复仅 float 转换，不能泛称有限性和范围均已校验。静音恢复只接受 bool，媒体实体本身未整体声明 assumed_state。 证据：`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/select.py:114`、`custom_components/epson_ef/number.py:322`、`custom_components/epson_ef/media_player.py:68`、`custom_components/epson_ef/coordinator.py:118`。

## 备注

本页由代码重建，未执行新的独立 A2 评审；实现与验证边界见[全局风险](../risk.md)。
