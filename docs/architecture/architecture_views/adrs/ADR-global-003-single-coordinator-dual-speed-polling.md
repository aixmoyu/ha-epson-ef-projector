---
project: ha-epson-ef-projector
type: adr
description: "选择 A：快轮探测健康/电源，后台按去重计划分批补读；写成功同步复制合并快照并通知监听者。 后台8s、每POST尝试2s，游标在await前推进。超时/不可达停批，成功产品探活恢复准入；客户端超时或取消不能释放固件cmdlock。关闭时取消并等待自有任务；raw服务仍旁路快照与语义锁。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-global-003
status: accepted
title: "单协调器发布快照并分离快慢读取"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/coordinator.py:61
  - custom_components/epson_ef/coordinator.py:86
  - custom_components/epson_ef/coordinator.py:148
  - custom_components/epson_ef/coordinator.py:210
  - custom_components/epson_ef/coordinator.py:248
  - custom_components/epson_ef/api.py:285
  - custom_components/epson_ef/api.py:473
  - custom_components/epson_ef/const.py:377
---

# ADR-003: 单协调器发布快照并分离快慢读取

## 状态

accepted。日期为本次代码重建日期；方案比较是依据当前约束的分析，不声称存在已核实的历史评选会议。

## 1. 背景

健康/电源探测需要及时发布，可选诊断可能慢或失败；实体写入也可能与旧读取交错。 证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/coordinator.py:248`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/const.py:377`。

## 2. 决策驱动因素

快刷新不 await 整批慢读；共享快照保持单一发布入口；已开始的旧读不能覆盖之后成功提交。 证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/coordinator.py:248`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/const.py:377`。

## 3. 候选方案

|方案|优点|代价与风险|
|-|-|-|
|A：协调器拥有快照、字段修订和后台诊断任务|当前实现统一发布并保留部分读数；支持预算续读与代际失效|仍共享设备全局锁；可选字段可能长期陈旧|
|B：每实体独立轮询并直接修改共享字典|局部代码容易起步|重复请求、监听遗漏及旧读覆盖竞争；未采用|

## 4. 决策结果

选择 A：快轮探测健康/电源，后台按去重计划分批补读；写成功同步复制合并快照并通知监听者。 证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/coordinator.py:248`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/const.py:377`。

### 4.1 实施要点

后台8s、每POST尝试2s，游标在await前推进。超时/不可达停批，成功产品探活恢复准入；客户端超时或取消不能释放固件cmdlock。关闭时取消并等待自有任务；raw服务仍旁路快照与语义锁。 证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/coordinator.py:248`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/const.py:377`。

## 备注

本页由代码重建，未执行新的独立 A2 评审；实现与验证边界见[全局风险](../risk.md)。
