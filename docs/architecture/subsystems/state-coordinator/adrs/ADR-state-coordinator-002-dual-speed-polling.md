---
project: "ha-epson-ef-projector"
type: adr
description: "快轮只等待探针，后台独立任务执行有预算的可选读取。单项超时停批、批预算取消和任务关闭分别处理，不把客户端解耦写成固件隔离。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-state-coordinator-002
status: accepted
title: "同一协调器管理快探测与后台慢诊断"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/coordinator.py:148
  - custom_components/epson_ef/coordinator.py:194
  - custom_components/epson_ef/coordinator.py:210
  - custom_components/epson_ef/const.py:377
---

# ADR-002：同一协调器管理快探测与后台慢诊断

## 状态

accepted。保留原ID/status；日期为本轮知识重建日期，不推断原始决策发生时间。


## 1. 背景

可选设置/诊断不应整批阻塞快探测；固件却以cmdlock串行覆盖Binder，因此仅拆分本地task不能保证快请求不受设备慢调用影响。证据：`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/const.py:377`。

## 2. 决策驱动因素

1. 快轮先发布健康/电源，不await整计划。证据：`custom_components/epson_ef/coordinator.py:173`。
2. 有预算且不饿死后项：游标await前推进，未完项下轮续读。证据：`custom_components/epson_ef/coordinator.py:218`。
3. 有任务所有权：旧代不得发布，关闭等待取消中任务。证据：`custom_components/epson_ef/coordinator.py:230`、`custom_components/epson_ef/coordinator.py:248`。

## 3. 候选方案

方案表依据源码反向重建，不声称曾有历史方案评选。

|方案|简述|优点|缺点/风险|
|-|-|-|-|
|A|快轮内同步全量读取|控制流简单|慢字段超时耦合健康刷新|
|B（现行）|同协调器后台有预算诊断|快轮不await整批，逐项发布并可续读|需要游标、代际、字段版本及集合回收；设备服务仍串行|

B的当前落点为 `custom_components/epson_ef/coordinator.py:194`、`custom_components/epson_ef/coordinator.py:210`；A只作结构对照。

## 4. 决策结果

采用B：唤醒27条、待机1条计划由API构造，协调器维护8s批预算、2s每POST尝试和0.2s让步。快轮按需create_task，当前任务指针未清前不重复启动；取消中旧任务仍由集合跟踪。证据：`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/coordinator.py:173`、`custom_components/epson_ef/coordinator.py:207`、`custom_components/epson_ef/const.py:380`。

### 4.1 实施要点

- 单项超时/断连使API置slow_read_blocked，协调器停批，成功前台产品探活清标记；外层批预算取消不保证触发该标记，也不撤销Binder调用。证据：`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:509`、`custom_components/epson_ef/coordinator.py:215`、`custom_components/epson_ef/coordinator.py:228`。
- 发布前generation/stopping保护；shutdown取消并gather集合后父类shutdown，再由入口关API。证据：`custom_components/epson_ef/coordinator.py:230`、`custom_components/epson_ef/coordinator.py:248`、`custom_components/epson_ef/__init__.py:333`。

## 备注

沿用先前跳过独立评审的决定，未经独立验证。测试与真机结果需查验执行记录；边界见[模块设计](../module_design.md)及[风险](../risk.md)。
