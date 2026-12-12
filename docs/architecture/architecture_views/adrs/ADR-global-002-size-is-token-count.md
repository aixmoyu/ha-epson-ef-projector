---
project: ha-epson-ef-projector
type: adr
description: "选择 A：只把 None 视为无参数，保留按单个空格切分的 token 数。 不要先 strip 或用字节长度替代。独立契约与定向 token_size_control 变异共同守护编码；此约定不证明任意原始命令安全。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-global-002
status: accepted
title: "按空格分隔 token 数编码 size"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/api.py:173
  - custom_components/epson_ef/api.py:187
  - custom_components/epson_ef/api.py:196
  - tests/fixtures/pjctl_contract.json:24
  - tools/check_mutations.py:1
---

# ADR-002: 按空格分隔 token 数编码 size

## 状态

accepted。日期为本次代码重建日期；方案比较是依据当前约束的分析，不声称存在已核实的历史评选会议。

## 1. 背景

固件 Binder 接口接收 size 与 params；字节长度或任意空白切分与当前协议编码不同。 证据：`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/api.py:187`、`custom_components/epson_ef/api.py:196`、`tests/fixtures/pjctl_contract.json:24`、`tools/check_mutations.py:1`。

## 2. 决策驱动因素

载荷与固件 App 调用约定一致；None、空串和连续空格的行为必须明确；测试预期独立于生产实现。 证据：`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/api.py:187`、`custom_components/epson_ef/api.py:196`、`tests/fixtures/pjctl_contract.json:24`、`tools/check_mutations.py:1`。

## 3. 候选方案

|方案|优点|代价与风险|
|-|-|-|
|A：None 为0，否则 len(params.split(" "))|与当前实现和已记录固件约定一致|连续空格和空串会计入空 token，不能随意规范化|
|B：字节数或 params.split()|实现习惯常见|改变多空格和空串语义，无法保证 Binder 参数数一致；未采用|

## 4. 决策结果

选择 A：只把 None 视为无参数，保留按单个空格切分的 token 数。 证据：`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/api.py:187`、`custom_components/epson_ef/api.py:196`、`tests/fixtures/pjctl_contract.json:24`、`tools/check_mutations.py:1`。

### 4.1 实施要点

不要先 strip 或用字节长度替代。独立契约与定向 token_size_control 变异共同守护编码；此约定不证明任意原始命令安全。 证据：`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/api.py:187`、`custom_components/epson_ef/api.py:196`、`tests/fixtures/pjctl_contract.json:24`、`tools/check_mutations.py:1`。

## 备注

本页由代码重建，未执行新的独立 A2 评审；实现与验证边界见[全局风险](../risk.md)。
