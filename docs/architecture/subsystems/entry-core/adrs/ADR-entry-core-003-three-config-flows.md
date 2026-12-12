---
project: ha-epson-ef-projector
type: adr
id: ADR-entry-core-003
description: "user验证可达/重复后创建，reconfigure核对已知serial并更新同一entry，options只改轮询间隔。采用稳定manager更新接口与监听器分支触发reload，setup优先options。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
status: accepted
title: "分离新增、重配和轮询选项流程"
date: 2026-12-12
date_kind: reconstruction
code_refs:
- custom_components/epson_ef/config_flow.py:37
- custom_components/epson_ef/config_flow.py:80
- custom_components/epson_ef/config_flow.py:148
---

# ADR-003: 分离新增、重配和轮询选项流程

## 状态

accepted，保留ID/状态；日期为重建日期，候选比较不声称已核实历史评选过程。

## 1. 背景

新增连接、设备地址改变和轮询间隔调整具有不同输入及身份风险。现行三入口复用API和身份helper，而重配保留entry_id及原data的其他字段。证据：`custom_components/epson_ef/config_flow.py:37`、`custom_components/epson_ef/config_flow.py:80`、`custom_components/epson_ef/config_flow.py:120`、`custom_components/epson_ef/config_flow.py:148`。

约束：HA最低2024.12.0，代码注释选择manager接口避免依赖更新版本的流程便捷API；真实HA矩阵另配置，不据注释直接宣称现场通过。证据：`hacs.json:3`、`custom_components/epson_ef/config_flow.py:118`、`.github/workflows/tests.yml:31`。

## 2. 决策驱动因素

1. 重配已知身份时明确缺失和不符；`custom_components/epson_ef/config_flow.py:102`。
2. 保留已有entry并依据监听器决定reload；`custom_components/epson_ef/config_flow.py:120`。
3. 轮询options覆盖初始data值，范围5–300；`custom_components/epson_ef/config_flow.py:158`、`custom_components/epson_ef/__init__.py:285`。

## 3. 候选方案

以下是基于实现约束的恢复分析。

|方案|优点|代价/风险|
|-|-|-|
|A（现行）：user/reconfigure/options|各入口参数和身份门控清楚，保持同一entry|需维护重复、缺serial和reload分支|
|B：删除重建或统一编辑所有参数|入口较少|身份连续性或配置边界不清，可能扩大一次编辑范围|

## 4. 决策结果

当前采用A。user允许初次serial缺失，重配已知身份则拒绝缺失；成功changed且无监听时显式reload，否则监听器处理。options使用有效值作为表单默认值，setup读取options优先。证据：`custom_components/epson_ef/config_flow.py:51`、`custom_components/epson_ef/config_flow.py:102`、`custom_components/epson_ef/config_flow.py:125`、`custom_components/epson_ef/config_flow.py:158`、`custom_components/epson_ef/__init__.py:285`。

### 4.1 实施要点

- 临时API在finally关闭；EpsonApiError回cannot_connect；`custom_components/epson_ef/config_flow.py:43`、`custom_components/epson_ef/config_flow.py:89`。
- 重配先身份与重复，再manager更新；`custom_components/epson_ef/config_flow.py:97`。
- ST定义包含错误serial、缺失serial、成功重配和options生效，具体结果另查测试记录；`tests/system/test_config_flow.py:46`、`tests/system/test_config_flow.py:73`。

## 备注

见[模块设计](../module_design.md)、[门控原则](../guidelines/principle-entry-core-001-idempotent-state-gates.md)。不从配置与测试存在推导远端CI或用户宿主已通过。
