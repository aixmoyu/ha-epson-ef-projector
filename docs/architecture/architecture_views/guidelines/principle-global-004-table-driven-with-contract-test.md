---
project: ha-epson-ef-projector
type: development-principle
description: "实体目录使用冻结且仅关键词构造的描述对象。稳定键、选项、翻译、协议编码和装配行为一起校验。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-global-004
principle_scope: global
principle_category: architecture
---

# 具名声明与消费契约联动

## 原则详细描述

实体目录使用冻结且仅关键词构造的描述对象。稳定键、选项、翻译、协议编码和装配行为一起校验。

## 为什么要这样

描述字段被 API 计划和多个平台共享；位置宽度或生产常量自证不能保证实际对外行为。证据：`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/api.py:473`、`tests/unit/test_const_contract.py:1`。

## 适用范围

const 声明、API 读取计划、实体装配和契约测试。

## 规则

- 按字段消费描述对象，不进行位置解包；命令编码由 API 承担。证据：`custom_components/epson_ef/const.py:54`、`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/api.py:410`。
- 变更声明同时核对唯一键、标签/原值映射、翻译与平台装配；独立协议预期另从冻结证据核对。证据：`tests/unit/test_const_contract.py:1`、`tests/unit/test_state_and_entities.py:1`、`tests/fixtures/pjctl_contract.json:24`。

## 反模式 / 禁止项

用元组长度代替声明行为契约，或让 mock 自动接受全部生产声明以证明实现正确。证据：`custom_components/epson_ef/const.py:17`、`tests/support/projector.py:1`。

## 修改检查清单

- [ ] 验证新增目录消费者、稳定标识和真实 HA 实体装配，不将方法数当覆盖率。证据：`tests/unit/test_const_contract.py:1`、`tests/system/test_lifecycle.py:31`。
