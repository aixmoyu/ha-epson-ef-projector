---
project: "ha-epson-ef-projector"
type: adr
description: "API可接收外部session，close只关闭拥有会话并清引用。未提供或已关闭时惰性自建并取得所有权；当前HA装配使用自建会话。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-pjctl-transport-004
status: accepted
title: "会话可注入并显式记录关闭所有权"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/api.py:95
  - custom_components/epson_ef/api.py:113
  - custom_components/epson_ef/api.py:119
---

# ADR-004: 会话可注入并显式记录关闭所有权

## 状态

accepted。保留原ID和状态；date为本轮知识重建日期，不推断原始决策发生日。


## 1. 背景

协议客户端可由HA装配、独立工具和测试调用，关闭资源不能误关外部拥有的会话。构造器接受可选session，当前HA入口未注入HA共享会话。证据：`custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/__init__.py:274`、`tools/verify_full.py:21`。

## 2. 决策驱动因素

1. 外部所有权：注入session不由API关闭。证据：`custom_components/epson_ef/api.py:105`、`custom_components/epson_ef/api.py:113`。
2. 惰性连接：未提供或外部已关闭时创建新session并取得所有权。证据：`custom_components/epson_ef/api.py:119`。
3. 调度资源先回收：装配失败与卸载路径应先关闭协调器诊断，再关session，防止后台任务访问已关闭连接。证据：`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:329`。

## 3. 候选方案

下表为基于当前接口重建的方案比较，不声称存在已核实历史评选。

|方案|简述|优点|缺点与风险|
|-|-|-|-|
|A（现行）|可选注入＋显式所有权|外部会话不会被误关，独立工具可直接使用|外部关闭/close后再用会转为自建，调用方需理解生命周期|
|B|始终自建并关闭|所有权简单|无法复用外部会话，测试与其他宿主更受限|

A实际构造与分支为 `custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/api.py:119`；B未实现。

## 4. 决策结果

采用A。close仅关闭_owns_session为真的现有会话，然后清引用；再次请求可新建。它不清认证缓存、计数或slow_read_blocked，不能将close写成实例完全重置。证据：`custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/api.py:113`、`custom_components/epson_ef/api.py:119`。

### 4.1 实施要点

- 当前HA每配置项创建具体API；setup失败/取消及正常卸载由入口管理清理。资源释放不意味着身份存储/注册表事务回滚。证据：`custom_components/epson_ef/__init__.py:274`、`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:129`。
- 已有模型测试明确外部guest.close不关session，owner.close才关闭；具体执行结果以测试记录为准。证据：`tests/unit/test_protocol_reference.py:241`。

## 备注

本页依据当前代码重建，沿用先前跳过独立评审的决定，未经独立验证。与[模块设计](../module_design.md)、[边界](../boundaries.md)及[风险](../risk.md)配套阅读。
