---
project: "ha-epson-ef-projector"
type: adr
description: "保留旧位置元组ADR编号与superseded状态。当前实现已是冻结、仅关键词构造的具名描述，历史方案不得作为现行开发约束。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-state-coordinator-001
status: superseded
title: "具名描述替代位置元组"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/const.py:17
  - custom_components/epson_ef/api.py:490
---

# ADR-001：具名描述替代位置元组

## 状态

superseded。保留原ID/status；日期为本轮知识重建日期，不推断原始决策发生时间。


## 1. 背景

本路径保留旧位置元组策略的历史编号及superseded状态；当前代码使用具名dataclass元素，tuple仅作为目录容器。本页不据当前代码推断旧策略的原始生效日期或会议过程。当前证据：`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/const.py:100`。

## 2. 决策驱动因素

1. 消费者按字段而非位置访问，降低宽度/顺序的隐含耦合。证据：`custom_components/epson_ef/api.py:490`。
2. 同一key连接缓存、翻译与身份后缀，仍需同步消费者契约。证据：`custom_components/epson_ef/select.py:49`。

## 3. 候选方案

以下为历史编号指向的策略与现行结构对照，不冒充已核实评选过程。

|方案|简述|优点|缺点/风险|
|-|-|-|-|
|A（历史编号所指）|位置元组传递字段|容器轻量|字段顺序和宽度形成隐含契约，不能作为现行规则|
|B（现行）|冻结具名描述，按字段消费|字段语义显式，构造仅关键词|键/选项/翻译与计划仍须联动|

B的当前实现为 `custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/const.py:54`；本页不补写未经核实的旧代码证据。

## 4. 决策结果

该ADR保留superseded历史状态；现行采用B，不恢复A。六类描述冻结/slots/kw_only，五份装配目录共25实体；光效选项不是四个实体。证据：`custom_components/epson_ef/const.py:9`、`custom_components/epson_ef/const.py:100`、`custom_components/epson_ef/const.py:241`、`custom_components/epson_ef/const.py:349`。

### 4.1 实施要点

目录改动同步API计划、平台装配及翻译；范围常量不等于所有API和恢复入口均有验证。证据：`custom_components/epson_ef/api.py:490`、`custom_components/epson_ef/select.py:49`、`custom_components/epson_ef/number.py:81`。

## 备注

沿用先前跳过独立评审的决定，未经独立验证。测试与真机结果需查验执行记录；边界见[模块设计](../module_design.md)及[风险](../risk.md)。
