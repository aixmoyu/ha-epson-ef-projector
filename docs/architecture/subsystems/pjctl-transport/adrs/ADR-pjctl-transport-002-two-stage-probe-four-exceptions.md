---
project: "ha-epson-ef-projector"
type: adr
description: "产品探活与灯时引擎分别解释活性和电源，已处理灯时失败归off。确认循环有含HTTP的总预算，API默认10s与HA调用45s分开，其他协议错误不冒充待机。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-pjctl-transport-002
status: accepted
title: "两级探针结合分类异常解释电源"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/api.py:46
  - custom_components/epson_ef/api.py:258
  - custom_components/epson_ef/api.py:285
  - custom_components/epson_ef/api.py:318
---

# ADR-002: 两级探针结合分类异常解释电源

## 状态

accepted。保留原ID和状态；date为本轮知识重建日期，不推断原始决策发生日。


## 1. 背景

单一HTTP失败无法同时表达设备不可达与待机：产品名在不同电源状态可探活，灯时仅引擎唤醒时可读。当前先产品后灯时；直接灯时读取和电源探针的错误契约不同。证据：`custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:371`。

## 2. 决策驱动因素

1. 活性与电源分开：产品超时归不可达，灯时已处理失败归off。证据：`custom_components/epson_ef/api.py:273`、`custom_components/epson_ef/api.py:294`。
2. 短暂切换允许复查：默认灯时命令FAIL可等1.5s重查，verify=False不重查该逻辑FAIL。证据：`custom_components/epson_ef/api.py:294`。
3. 确认有整轮预算：剩余时间传wait_for，覆盖请求及认证重试；API错误可提前False。证据：`custom_components/epson_ef/api.py:318`。

## 3. 候选方案

候选表是依据源码约束的重建，不是已确认的历史评选记录。

|方案|简述|优点|缺点与风险|
|-|-|-|-|
|A（现行）|产品活性＋灯时引擎；确认循环包裹剩余总预算|区分不可达与待机，确认有边界|多次请求；普通probe本身无同样整轮预算，其他协议错误仍可传播|
|B|仅探TCP或任意单GET|请求少|TCP存活不能说明引擎开启；引擎失败不能独立判网络离线|

A的实际落点为 `custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:318`；B未实现。

## 4. 决策结果

采用A。产品探活超时转换EpsonApiUnavailable；灯时网络/超时返回off，FAIL按verify设置重查；成功但数字不可解析仍on。坏响应结构等其他EpsonApiError不统一转off。四类指基类与三个子类，不是互不相干的四种异常；request已包装resultCode转换的TypeError/ValueError，直接get_light_time仍可能ValueError。证据：`custom_components/epson_ef/api.py:46`、`custom_components/epson_ef/api.py:228`、`custom_components/epson_ef/api.py:294`、`custom_components/epson_ef/api.py:377`。

### 4.1 实施要点

- wait_for_state参数默认10s，HA媒体调用传45s，仅确认阶段含HTTP/重试；初始probe、按键与后续refresh在外。未确认刷新后抛错。证据：`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/const.py:74`。
- 前台产品探活成功还清slow_read_blocked，为可选读恢复提供依据；这不建立设备状态缓存。证据：`custom_components/epson_ef/api.py:285`。

## 备注

本页依据当前代码重建，沿用先前跳过独立评审的决定，未经独立验证。与[模块设计](../module_design.md)、[边界](../boundaries.md)及[风险](../risk.md)配套阅读。
