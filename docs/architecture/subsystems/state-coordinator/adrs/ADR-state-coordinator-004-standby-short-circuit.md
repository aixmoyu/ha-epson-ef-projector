---
project: "ha-epson-ef-projector"
type: adr
description: "待机计划只保留启动模式，引擎值保留最后已知。实际电源变化或重连立即使诊断到期，独立于乐观快照和每12轮的常规补读触发。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-state-coordinator-004
status: accepted
title: "待机缩减计划并在唤醒重建诊断"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/coordinator.py:166
  - custom_components/epson_ef/coordinator.py:194
  - custom_components/epson_ef/api.py:487
---

# ADR-004：待机缩减计划并在唤醒重建诊断

## 状态

accepted。保留原ID/status；日期为本轮知识重建日期，不推断原始决策发生时间。


## 1. 背景

待机时引擎可选字段不可读，继续完整计划会增加无效等待；但乐观UI状态不能用作实际电源观察，否则唤醒或重连可能错过及时补读。证据：`custom_components/epson_ef/api.py:487`、`custom_components/epson_ef/coordinator.py:166`。

## 2. 决策驱动因素

1. 按实际电源缩减计划：API的awake=False只保留启动模式。证据：`custom_components/epson_ef/api.py:487`、`custom_components/epson_ef/api.py:497`。
2. 电源变化/上次刷新失败立即换代与due，不等第12轮。证据：`custom_components/epson_ef/coordinator.py:168`。
3. 保留旧引擎值但不承诺新鲜度，已有状态展示可读取最后已知字段。证据：`custom_components/epson_ef/coordinator.py:65`、`custom_components/epson_ef/sensor.py:57`。

## 3. 候选方案

以下为依据代码重建的取舍，不冒充历史会议记录。

|方案|简述|优点|缺点/风险|
|-|-|-|-|
|A|待机仍执行完整计划|控制流统一|引擎失败及挂起增加无效请求，快服务仍可能受固件锁阻塞|
|B（现行）|待机缩为启动模式，唤醒/重连重建诊断|减少无效读，及时补读|待机引擎字段仍是旧值，没有统一TTL|

B由 `custom_components/epson_ef/api.py:487`、`custom_components/epson_ef/coordinator.py:166` 实现；A只作替代结构比较。

## 4. 决策结果

采用B。观察值保存在_observed_state，与乐观data.state分开。状态变化/重连换代，取消旧任务并清游标；新计划由API按state==on构造。常规每12轮、成功非空settings/diag提交也可due。证据：`custom_components/epson_ef/coordinator.py:105`、`custom_components/epson_ef/coordinator.py:166`、`custom_components/epson_ef/coordinator.py:184`、`custom_components/epson_ef/coordinator.py:194`。

### 4.1 实施要点

- 唤醒27条、待机1条都是逻辑计划，不是认证往返后的HTTP总数保证；默认15s快轮/每12轮不等于严格180s完成补读。证据：`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/api.py:205`、`custom_components/epson_ef/const.py:73`、`custom_components/epson_ef/const.py:310`。
- 可选慢读超时仍受停批信号及前台探活恢复限制；不将待机计划缩减写成固件服务隔离。证据：`custom_components/epson_ef/coordinator.py:228`、`custom_components/epson_ef/api.py:285`。

## 备注

沿用先前跳过独立评审的决定，未经独立验证。测试与真机结果需查验执行记录；边界见[模块设计](../module_design.md)及[风险](../risk.md)。
