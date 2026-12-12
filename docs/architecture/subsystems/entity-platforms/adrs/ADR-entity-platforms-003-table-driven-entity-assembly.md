---
project: ha-epson-ef-projector
type: adr
description: 通用设置、氛围开关、RGB和按钮从const的不可变具名目录装配，按字段消费。特殊对焦、氛围模式等仍由专用类处理。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-entity-platforms-003
status: accepted
title: 按具名描述装配重复实体
date: '2026-12-09'
date_kind: reconstruction
code_refs:
- custom_components/epson_ef/const.py:17
- custom_components/epson_ef/switch.py:29
- custom_components/epson_ef/number.py:41
- custom_components/epson_ef/button.py:17
---

# ADR-003: 按具名描述装配重复实体

## 状态

accepted。保留既有编号和状态；date为原重建日期，当前正文按本基线重新核对，不声称还原历史会议或原始决策日期。候选方案为基于代码约束的重建比较。

## 1. 背景

多个平台共享稳定键、选项及动作定义；使用具名字段可避免隐含元组宽度成为消费者契约，公共身份元数据归EpsonEntity。

证据：`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/switch.py:29`、`custom_components/epson_ef/number.py:41`、`custom_components/epson_ef/button.py:17`。

## 2. 决策驱动因素

1. 稳定键/翻译/动作保持一致；依据上述代码。
2. 降低重复装配和位置耦合；依据上述代码。
3. 保留特殊状态及算法的专用类；依据上述代码。

## 3. 候选方案

|方案|优点|缺点与风险|定位|
|-|-|-|-|
|A：具名不可变目录+通用类|字段清晰，复用键/选项/动作|仍需联动消费者和语言资源|当前|
|B：逐实体硬编码/位置元组|小规模初始直接|重复逻辑或隐式宽度契约|替代比较|

### Option A

A：具名不可变目录+通用类：字段清晰，复用键/选项/动作；仍需联动消费者和语言资源。

### Option B

B：逐实体硬编码/位置元组：小规模初始直接；重复逻辑或隐式宽度契约。

## 4. 决策结果

采用A；定义冻结且仅关键词构造。EpsonEntity处理base_id和DeviceInfo，目录消费者只读字段，不把所有特殊类强行统一。

### 4.1 实施要点

当前35实体稳定标识和三份翻译受离线契约及真实HA装配断言约束；存在断言不等于本轮已执行通过。证据：`tests/unit/test_const_contract.py:59`、`tests/unit/test_state_and_entities.py:349`、`tests/system/test_lifecycle.py:31`。

## 备注

本次为作者重生成而非独立评审，沿用用户跳过；未声明本轮测试或远端CI通过。真实HA服务/持久化有可执行入口，物理设备故障仍需独立验收。证据：`tests/system/test_lifecycle.py:239`、`tests/system/test_lifecycle.py:434`、`tests/fixtures/pjctl_contract.json:25`。
