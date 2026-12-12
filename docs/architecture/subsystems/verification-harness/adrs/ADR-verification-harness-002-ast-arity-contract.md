---
project: ha-epson-ef-projector
type: adr
id: ADR-verification-harness-002
description: "保留旧位置宽度ADR及superseded状态。当前目录验证冻结具名描述、稳定键/选项/翻译，并由独立协议和实体装配断言守护行为。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
status: superseded
title: "位置元组宽度契约已被具名语义与装配验证替代"
date: 2026-12-12
date_kind: reconstruction
code_refs:
- tests/unit/test_const_contract.py:1
- tests/unit/test_const_contract.py:36
- tests/unit/test_state_and_entities.py:349
- tests/unit/test_protocol_reference.py:39
---

# ADR-002: 位置元组宽度契约已被具名语义与装配验证替代

## 状态

superseded，保留历史编号。日期为本次重建日期，当前替代关系直接来自测试源码注释，不声称恢复了历史会议或准确决策时间；见 `tests/unit/test_const_contract.py:1`。

## 1. 背景

位置行扩宽曾破坏消费者解包并令实体不可用，现行定义改为冻结、仅关键词构造的dataclass。当前约束转为键、选项、翻译和对外身份，而非行宽。证据：`tests/unit/test_const_contract.py:1`、`tests/unit/test_const_contract.py:44`、`tests/unit/test_const_contract.py:52`。

## 2. 决策驱动因素

1. 明确字段契约，避免消费者靠位置；`tests/unit/test_const_contract.py:52`。
2. 保持稳定选项/翻译和35个unique_id；`tests/unit/test_const_contract.py:59`、`tests/unit/test_const_contract.py:77`、`tests/unit/test_state_and_entities.py:349`。
3. 目录正确不等于wire正确，应核对独立命令和值域；`tests/unit/test_protocol_reference.py:39`。

## 3. 候选方案

候选是恢复分析，不声称存在已核实的历史评选。

|方案|简述|优点|代价/风险|
|-|-|-|-|
|A（历史）|位置元组宽度检查|能发现某类解包不匹配|绑定旧表示，不能守护键/选项/身份语义|
|B（现行）|具名契约＋独立wire＋装配/行为断言|覆盖结构与对外语义|多项契约需要联动维护，仍不证明全部现场行为|

## 4. 决策结果

现行采用B；A仅为历史，不能作为新增目录字段的设计要求。冻结、关键词、翻译和装配断言均直接执行当前定义，独立wire判据来自冻结契约。证据：`tests/unit/test_const_contract.py:36`、`tests/unit/test_state_and_entities.py:349`、`tests/unit/test_protocol_reference.py:39`。

### 4.1 实施要点

- 新表进入TABLE_SOURCES，写实体翻译及选项联动；`tests/unit/test_const_contract.py:27`、`tests/unit/test_const_contract.py:59`。
- 同时核对对外标识、载荷和失败不发布；`tests/unit/test_state_and_entities.py:349`、`tests/unit/test_protocol_reference.py:102`、`tests/unit/test_entity_behaviors.py:51`。

## 备注

见[声明原则](../guidelines/principle-verification-harness-002-static-contract-first.md)。superseded历史不是当前缺陷；独立模型的物理局限见 `tests/fixtures/pjctl_contract.json:25`。
