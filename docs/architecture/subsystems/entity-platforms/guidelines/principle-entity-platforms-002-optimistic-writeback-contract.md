---
project: ha-epson-ef-projector
type: development-principle
description: 可回读值投影协调器快照，写成功调用async_commit_state。恢复通过async_restore_setting仅填缺失，不再维护独立本地镜像。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-entity-platforms-002
principle_scope: module
principle_category: 工程
---

# 可读状态成功后统一提交

## 原则详细描述

可回读值投影协调器快照，写成功调用async_commit_state。恢复通过async_restore_setting仅填缺失，不再维护独立本地镜像。

## 为什么要这样

复制合并、字段修订和监听通知共同阻止旧读覆盖成功写入，并同步同源媒体属性。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`、`tests/unit/test_state_and_entities.py:428`。

## 适用范围

本模块公共基类与七个平台；跨模块接口见[模块设计](../module_design.md)，状态/锁归属以规则中的源码为准。

## 规则

- 写失败不提交；通用switch提交即可，select/可读number另外请求刷新，不泛化全部动作行为；`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/select.py:82`。
- 恢复只填缺失实时字段；数值float解析不等于范围校验；`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/number.py:81`。

## 反模式 / 禁止项

原地改coordinator.data、只通知自身、用恢复覆盖已读值，或宣称raw服务自动提交。

## 修改检查清单

- [ ] 核对失败保持、同源通知与恢复竞争；`tests/unit/test_entity_behaviors.py:51`、`tests/unit/test_entity_behaviors.py:512`、`tests/unit/test_state_and_entities.py:428`。
- [ ] 区分已有可执行断言、本轮执行结果与真机验收；模型局限见 `tests/fixtures/pjctl_contract.json:25`。
