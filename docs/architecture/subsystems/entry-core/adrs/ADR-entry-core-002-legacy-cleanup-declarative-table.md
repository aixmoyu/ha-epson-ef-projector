---
project: ha-epson-ef-projector
type: adr
id: ADR-entry-core-002
description: "入口用实体域/后缀表与新旧身份前缀组成准确标识，删除本配置项的退役registry记录。历史替代过程保留原因，不能视为当前曝光功能。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
status: accepted
title: "以本项声明表清理退役实体"
date: 2026-12-12
date_kind: reconstruction
code_refs:
- custom_components/epson_ef/__init__.py:179
- custom_components/epson_ef/__init__.py:222
- tests/unit/test_regressions.py:249
---

# ADR-002: 以本项声明表清理退役实体

## 状态

accepted，保留原ID/状态。日期为本次重建，不声称准确历史决策时间；候选比较是恢复分析。

## 1. 背景

不再创建某实体不会自动移除其HA注册表记录，入口docstring记录了sensor/选择器/按钮等退役原因。需要保护本项有效实体和其他设备，同时清除明确的旧记录。证据：`custom_components/epson_ef/__init__.py:182`、`custom_components/epson_ef/__init__.py:188`、`tests/unit/test_regressions.py:249`。

## 2. 决策驱动因素

1. 精确本配置项、实体域和unique_id，不按显示名；`custom_components/epson_ef/__init__.py:253`、`custom_components/epson_ef/__init__.py:264`。
2. base_id与当前地址前缀兼容；`custom_components/epson_ef/__init__.py:256`。
3. 退役历史可追溯，未确认物理作用的旧项不重新曝光；`custom_components/epson_ef/__init__.py:195`、`custom_components/epson_ef/__init__.py:209`。

## 3. 候选方案

未核实历史评选；仅比较当前结构与替代方式。

|方案|优点|代价/风险|
|-|-|-|
|A（现行）：域/后缀表＋本项遍历|范围明确，可联动回归保护新旧前缀|新增/退役需维护表，删除无自动回滚|
|B：不清理或按名称模糊删除|初始实现少|残留孤儿或误伤无关实体，显示名并非稳定身份|

## 4. 决策结果

当前采用A；在首刷新/平台forward前调用定向清理。历史standby_mode先sensor→select、后select退役，属于多阶段过程，不意味着当前仍曝光其中旧项。证据：`custom_components/epson_ef/__init__.py:188`、`custom_components/epson_ef/__init__.py:205`、`custom_components/epson_ef/__init__.py:291`。

### 4.1 实施要点

- 每个平台/后缀声明组合两个前缀，只遍历本项；`custom_components/epson_ef/__init__.py:222`、`custom_components/epson_ef/__init__.py:253`。
- 不复用误解的registry参数顺序；domain为实体域、platform为集成域；`custom_components/epson_ef/__init__.py:259`。
- 资源补偿不重建已删除registry项；`custom_components/epson_ef/__init__.py:266`、`custom_components/epson_ef/__init__.py:305`。

## 备注

[清理原则](../guidelines/principle-entry-core-004-registry-debt-cleanup.md)与 `tests/system/test_identity.py:117` 提供维护和测试入口；执行结果以测试记录为准。
