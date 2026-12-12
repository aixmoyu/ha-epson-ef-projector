---
project: ha-epson-ef-projector
type: adr
description: 电源键是盲切换，同一媒体实体的完整操作锁覆盖新探测、按需按键、乐观提交、确认及刷新。确认失败刷新后抛错；45s只限制确认阶段内部。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-entity-platforms-004
status: accepted
title: 电源盲切换先探测并确认
date: '2026-12-09'
date_kind: reconstruction
code_refs:
- custom_components/epson_ef/media_player.py:65
- custom_components/epson_ef/media_player.py:159
- custom_components/epson_ef/media_player.py:174
- custom_components/epson_ef/const.py:74
- custom_components/epson_ef/api.py:318
---

# ADR-004: 电源盲切换先探测并确认

## 状态

accepted。保留既有编号和状态；date为原重建日期，当前正文按本基线重新核对，不声称还原历史会议或原始决策日期。候选方案为基于代码约束的重建比较。

## 1. 背景

重复开机请求不能每次都发键26，否则设备已开时会反向关闭。已记录HB71唤醒引擎可读晚于Android Awake，短确认预算会过早失败；单次观测不代表所有固件时限。

证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/api.py:318`。

## 2. 决策驱动因素

1. 锁内依据新观察决定是否按键；依据上述代码。
2. 确认与目标乐观值分别表达；依据上述代码。
3. 确认未成功以错误返回并刷新校准；依据上述代码。

## 3. 候选方案

|方案|优点|缺点与风险|定位|
|-|-|-|-|
|A：锁内探测/按需键/确认/刷新|避免同实体并发重复翻转，校准状态|增加等待；外部控制不受锁约束|当前|
|B：无条件发送电源键|请求少、代码短|相同目标或并发可能反向操作|替代比较|

### Option A

A：锁内探测/按需键/确认/刷新：避免同实体并发重复翻转，校准状态；增加等待；外部控制不受锁约束。

### Option B

B：无条件发送电源键：请求少、代码短；相同目标或并发可能反向操作。

## 4. 决策结果

采用A。已达目标直接返回；未达才按键并乐观提交，确认后刷新。确认False警告并await刷新，随后抛HomeAssistantError。

### 4.1 实施要点

HA传45s给wait_for_state，包含确认内HTTP/重试；前置_probe、_key、后续coordinator刷新及锁等待不在此预算。API默认仍10s，raw/遥控器旁路操作锁。证据：`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/services.py:51`。

## 备注

本次为作者重生成而非独立评审，沿用用户跳过；未声明本轮测试或远端CI通过。真实HA服务/持久化有可执行入口，物理设备故障仍需独立验收。证据：`tests/system/test_lifecycle.py:239`、`tests/system/test_lifecycle.py:434`、`tests/fixtures/pjctl_contract.json:25`。
