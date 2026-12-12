---
project: ha-epson-ef-projector
type: adr
description: 保留历史“乐观写后回填”编号；分散直接改缓存的策略已被协调器commit/restore取代。当前写成功后复制发布、修订字段并通知同源实体。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-entity-platforms-001
status: superseded
title: 共享可读状态改为统一提交
date: '2026-12-09'
date_kind: reconstruction
code_refs:
- custom_components/epson_ef/switch.py:87
- custom_components/epson_ef/coordinator.py:61
- custom_components/epson_ef/coordinator.py:86
---

# ADR-001: 共享可读状态改为统一提交

## 状态

superseded。保留既有编号和状态；date为原重建日期，当前正文按本基线重新核对，不声称还原历史会议或原始决策日期。候选方案为基于代码约束的重建比较。

## 1. 背景

同一可读字段还展示于媒体附加属性，实体只改自身状态会漏通知；旧异步读也可能晚于成功写返回。当前实现把版本和发布归协调器。

证据：`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`。

## 2. 决策驱动因素

1. 同源状态一致与旧读竞争保护；依据上述代码。
2. 可读共享快照与不可读本地值分离；依据上述代码。
3. 恢复仅补缺失且不改变在线健康；依据上述代码。

## 3. 候选方案

|方案|优点|缺点与风险|定位|
|-|-|-|-|
|A：分散改缓存/自身状态|局部实现短|所有权分散、监听遗漏和旧读覆盖|历史被取代策略|
|B：统一commit/restore|集中复制、版本、通知和恢复|消费者须遵循入口；raw旁路|当前实现|

### Option A

A：分散改缓存/自身状态：局部实现短；所有权分散、监听遗漏和旧读覆盖。

### Option B

B：统一commit/restore：集中复制、版本、通知和恢复；消费者须遵循入口；raw旁路。

## 4. 决策结果

当前采用B，取代A式回填。status保留superseded指历史策略被取代，不将A写成现状；替代实现链接[协调器设计](../../state-coordinator/module_design.md)。

### 4.1 实施要点

通用switch成功commit而不额外刷新；select和可读number再请求刷新，不能泛化为所有平台均立即await刷新。证据：`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/number.py:106`。

## 备注

本次为作者重生成而非独立评审，沿用用户跳过；未声明本轮测试或远端CI通过。真实HA服务/持久化有可执行入口，物理设备故障仍需独立验收。证据：`tests/system/test_lifecycle.py:239`、`tests/system/test_lifecycle.py:434`、`tests/fixtures/pjctl_contract.json:25`。
