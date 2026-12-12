---
project: ha-epson-ef-projector
type: development-principle
description: 平台只表达HA动作，固件编码归API，完整对焦和RGB算法留其实际所有者。属性读取不发设备请求。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-entity-platforms-001
principle_scope: module
principle_category: 工程
---

# 实体调用语义接口

## 原则详细描述

平台只表达HA动作，固件编码归API，完整对焦和RGB算法留其实际所有者。属性读取不发设备请求。

## 为什么要这样

共用语义入口避免平台重复payload和并发算法；按钮只传具名定义，number不复制闭环。证据：`custom_components/epson_ef/button.py:51`、`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/number.py:289`。

## 适用范围

本模块公共基类与七个平台；跨模块接口见[模块设计](../module_design.md)，状态/锁归属以规则中的源码为准。

## 规则

- 新增动作先核对API语义和const实测约束；`custom_components/epson_ef/const.py:54`、`custom_components/epson_ef/api.py:410`。
- property只读快照或本地假定值；`custom_components/epson_ef/select.py:71`、`custom_components/epson_ef/sensor.py:86`。

## 反模式 / 禁止项

在平台拼原始请求、复制对焦/RGB锁与算法，或在property await网络。

## 修改检查清单

- [ ] 核对独立HTTP实体动作及HA服务路径；`tests/unit/test_entity_behaviors.py:20`、`tests/system/test_lifecycle.py:239`。
- [ ] 区分已有可执行断言、本轮执行结果与真机验收；模型局限见 `tests/fixtures/pjctl_contract.json:25`。
