---
project: ha-epson-ef-projector
type: adr
description: "选择 A：使用 _power_lock 串行化操作；HA 传入 45s 确认预算，确认失败刷新后抛 HomeAssistantError。 45s 只覆盖 wait_for_state 内探测、HTTP/重试和间隔；初始探测、按键及后续刷新在外。API 默认参数仍为10s。样本17.28s不是全部机型的启动上界，客户端超时也不撤销固件调用。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-global-005
status: accepted
title: "电源先探测并锁住切换和确认流程"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/media_player.py:65
  - custom_components/epson_ef/media_player.py:159
  - custom_components/epson_ef/media_player.py:174
  - custom_components/epson_ef/api.py:318
  - custom_components/epson_ef/const.py:74
  - tests/fixtures/hb71_wake_timing.json:1
---

# ADR-005: 电源先探测并锁住切换和确认流程

## 状态

accepted。日期为本次代码重建日期；方案比较是依据当前约束的分析，不声称存在已核实的历史评选会议。

## 1. 背景

KEYCODE_POWER 是盲切换；两个并发的开关机动作若只发键，会重复翻转设备状态。HB71 样本还显示 Android Awake 早于引擎读就绪。 证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/const.py:74`、`tests/fixtures/hb71_wake_timing.json:1`。

## 2. 决策驱动因素

根据成功探测结果决定是否发键；同一媒体实体完整操作互斥；无法确认时必须让调用方知道失败。 证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/const.py:74`、`tests/fixtures/hb71_wake_timing.json:1`。

## 3. 候选方案

|方案|优点|代价与风险|
|-|-|-|
|A：锁内探测、必要切换、确认并刷新|当前实现避免本实体重复盲切换；确认失败可观察|外部遥控器、raw 服务和其他客户端仍可旁路；整个动作不只有确认预算|
|B：每次无条件发电源键并乐观返回|响应步骤少|可能反向关机，确认失败仍被视为成功；未采用|

## 4. 决策结果

选择 A：使用 _power_lock 串行化操作；HA 传入 45s 确认预算，确认失败刷新后抛 HomeAssistantError。 证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/const.py:74`、`tests/fixtures/hb71_wake_timing.json:1`。

### 4.1 实施要点

45s 只覆盖 wait_for_state 内探测、HTTP/重试和间隔；初始探测、按键及后续刷新在外。API 默认参数仍为10s。样本17.28s不是全部机型的启动上界，客户端超时也不撤销固件调用。 证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/const.py:74`、`tests/fixtures/hb71_wake_timing.json:1`。

## 备注

本页由代码重建，未执行新的独立 A2 评审；实现与验证边界见[全局风险](../risk.md)。
