---
project: ha-epson-ef-projector
type: adr
description: "选择 A：EpsonApi 接收地址与可选 session，独立处理认证和语义操作，HA 入口负责资源所有权。 自建或替代已关闭会话由 API 关闭；注入且未关闭的会话不误关。HTTP 失败不证明设备未执行写入，raw 服务也不受全部语义保护。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-global-001
status: accepted
title: "使用固件 pjctl HTTP 作为设备控制通道"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/api.py:95
  - custom_components/epson_ef/api.py:113
  - custom_components/epson_ef/api.py:119
  - custom_components/epson_ef/api.py:145
  - custom_components/epson_ef/__init__.py:270
  - tests/support/projector.py:1
---

# ADR-001: 使用固件 pjctl HTTP 作为设备控制通道

## 状态

accepted。日期为本次代码重建日期；方案比较是依据当前约束的分析，不声称存在已核实的历史评选会议。

## 1. 背景

集成、工具与验证需要共享明确的本地控制语义。当前实现使用 /api/pjctl、Digest 和惰性 aiohttp 会话，不使用 HA ADB 接口执行运行时控制。 证据：`custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/api.py:113`、`custom_components/epson_ef/api.py:119`、`custom_components/epson_ef/api.py:145`、`custom_components/epson_ef/__init__.py:270`、`tests/support/projector.py:1`。

## 2. 决策驱动因素

协议可独立加载；身份和 HA 生命周期归接入层；会话所有权必须明确。 证据：`custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/api.py:113`、`custom_components/epson_ef/api.py:119`、`custom_components/epson_ef/api.py:145`、`custom_components/epson_ef/__init__.py:270`、`tests/support/projector.py:1`。

## 3. 候选方案

|方案|优点|代价与风险|
|-|-|-|
|A：pjctl HTTP + Digest|当前实现；协议层可独立复用|依赖固件 HTTP/Binder；公共凭据和明文传输需可信局域网|
|B：在各平台或外部执行器中重复控制逻辑|可以直接贴合各入口|协议与生命周期耦合，产生多份载荷和故障语义；未被当前实现采用|

## 4. 决策结果

选择 A：EpsonApi 接收地址与可选 session，独立处理认证和语义操作，HA 入口负责资源所有权。 证据：`custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/api.py:113`、`custom_components/epson_ef/api.py:119`、`custom_components/epson_ef/api.py:145`、`custom_components/epson_ef/__init__.py:270`、`tests/support/projector.py:1`。

### 4.1 实施要点

自建或替代已关闭会话由 API 关闭；注入且未关闭的会话不误关。HTTP 失败不证明设备未执行写入，raw 服务也不受全部语义保护。 证据：`custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/api.py:113`、`custom_components/epson_ef/api.py:119`、`custom_components/epson_ef/api.py:145`、`custom_components/epson_ef/__init__.py:270`、`tests/support/projector.py:1`。

## 备注

本页由代码重建，未执行新的独立 A2 评审；实现与验证边界见[全局风险](../risk.md)。
