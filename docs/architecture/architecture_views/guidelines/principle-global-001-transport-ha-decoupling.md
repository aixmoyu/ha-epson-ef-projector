---
project: ha-epson-ef-projector
type: development-principle
description: "协议编码集中于不依赖 HA 的客户端；身份与平台生命周期由 HA 适配层承担。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-global-001
principle_scope: global
principle_category: architecture
---

# 协议边界与 HA 接入分离

## 原则详细描述

协议编码集中于不依赖 HA 的客户端；身份与平台生命周期由 HA 适配层承担。

## 为什么要这样

API 可被工具与真实回环 HTTP 测试直接使用，平台共用身份和 DeviceInfo，避免复制多套协议。证据：`custom_components/epson_ef/api.py:3`、`custom_components/epson_ef/entity.py:13`、`tests/unit/test_protocol_reference.py:56`。

## 适用范围

协议、平台、测试与设备工具。

## 规则

- 实体调用语义 API，不在平台拼 pjctl 参数；描述对象通过字段消费。证据：`custom_components/epson_ef/button.py:51`、`custom_components/epson_ef/select.py:82`。
- 公共身份和设备信息归 EpsonEntity；按钮、连通性保留自己的可用性例外。证据：`custom_components/epson_ef/entity.py:13`、`custom_components/epson_ef/button.py:46`。

## 反模式 / 禁止项

把 HA 对象导入 api.py，或让独立模型引用生产目录来产生预期，会破坏复用或验证独立性。证据：`custom_components/epson_ef/api.py:3`、`tests/support/projector.py:1`。

## 修改检查清单

- [ ] 核对导入、语义入口与平台装配，协议回环和真实 HA ST 分层验证。证据：`tests/unit/test_protocol_reference.py:56`、`tests/system/conftest.py:64`。
