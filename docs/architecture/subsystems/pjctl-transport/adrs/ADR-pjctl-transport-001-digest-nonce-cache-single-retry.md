---
project: "ha-epson-ef-projector"
type: adr
description: "缓存challenge并同步递增nonce-count，首次401刷新后仅额外一次POST。超时与网络错误清缓存；有限重试不等于整个业务动作总预算。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-pjctl-transport-001
status: accepted
title: "缓存Digest挑战并只额外尝试一次401"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/api.py:106
  - custom_components/epson_ef/api.py:145
  - custom_components/epson_ef/api.py:205
  - custom_components/epson_ef/api.py:244
---

# ADR-001: 缓存Digest挑战并只额外尝试一次401

## 状态

accepted。保留原ID和状态；date为本轮知识重建日期，不推断原始决策发生日。


## 1. 背景

每条命令都先无认证会重复挑战往返，旧nonce又可能被固件拒绝。当前请求可带缓存认证，首次401才更新挑战；API没有全局HTTP互斥锁。证据：`custom_components/epson_ef/api.py:106`、`custom_components/epson_ef/api.py:205`。

## 2. 决策驱动因素

1. 减少重复挑战往返：缓存已有nonce/realm/qop，成功后继续复用。证据：`custom_components/epson_ef/api.py:108`、`custom_components/epson_ef/api.py:207`。
2. 有界失败：只允许首次401刷新后再试一次，避免无限认证重试。证据：`custom_components/epson_ef/api.py:205`、`custom_components/epson_ef/api.py:237`。
3. 并发计数：nonce-count自增无await，避免同客户端协程复用计数；不提供业务操作互斥。证据：`custom_components/epson_ef/api.py:145`。

## 3. 候选方案

以下是基于实际结构重建的比较，不声称曾发生历史方案评选。

|方案|简述|优点|缺点与风险|
|-|-|-|-|
|A（现行）|缓存challenge，首次401更新后仅重试一次|减少往返，有结束边界|需要维护nonce和同步计数；失败时还须失效缓存|
|B|每条命令从挑战开始|无跨命令认证状态|增加重复往返，仍需处理挑战解析与失败|

A的实际落点为 `custom_components/epson_ef/api.py:125`、`custom_components/epson_ef/api.py:205`；B只作结构对照，不写成已有实现。

## 4. 决策结果

采用A。nonce-count由客户端同步生成；首次401解析challenge并清计数，第二次仍失败即上抛。POST超时/网络错误清认证缓存，后续请求可重新挑战；一般协议错误不统一清缓存。证据：`custom_components/epson_ef/api.py:125`、`custom_components/epson_ef/api.py:237`、`custom_components/epson_ef/api.py:244`。

### 4.1 实施要点

- 默认10s是每POST尝试，不能当双尝试总时长；只有wait_for_state另用剩余预算包裹确认探测。证据：`custom_components/epson_ef/api.py:186`、`custom_components/epson_ef/api.py:324`。
- 计数唯一与设备命令隔离分开：固件cmdlock是服务端行为，客户端超时不会取消Binder调用。证据：`custom_components/epson_ef/api.py:285`。

## 备注

本页依据当前代码重建，沿用先前跳过独立评审的决定，未经独立验证。与[模块设计](../module_design.md)、[边界](../boundaries.md)及[风险](../risk.md)配套阅读。
