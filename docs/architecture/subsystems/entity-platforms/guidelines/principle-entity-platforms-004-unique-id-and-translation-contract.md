---
project: ha-epson-ef-projector
type: development-principle
description: 公共基类使用base_id与稳定后缀，具名目录key连接翻译、状态键和动作。新增实体联动语言资源、全量装配及遗留清理。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-entity-platforms-004
principle_scope: module
principle_category: 工程
---

# 保持实体标识与翻译契约

## 原则详细描述

公共基类使用base_id与稳定后缀，具名目录key连接翻译、状态键和动作。新增实体联动语言资源、全量装配及遗留清理。

## 为什么要这样

改key会影响HA注册表身份与显示；base_id由入口持久选择，实体不能随IP重建。证据：`custom_components/epson_ef/entity.py:22`、`custom_components/epson_ef/__init__.py:81`、`custom_components/epson_ef/select.py:49`。

## 适用范围

本模块公共基类与七个平台；跨模块接口见[模块设计](../module_design.md)，状态/锁归属以规则中的源码为准。

## 规则

- 按具名字段消费目录，不位置解包；`custom_components/epson_ef/switch.py:29`、`custom_components/epson_ef/const.py:17`。
- 核对35实体unique_id、translation_key、选项和值域；改退役实体交入口清理；`tests/unit/test_state_and_entities.py:349`、`tests/unit/test_const_contract.py:59`、`custom_components/epson_ef/__init__.py:179`。

## 反模式 / 禁止项

可变地址直接作为新实体前缀，改目录键而不处理旧实体，或按类名推断对外能力。

## 修改检查清单

- [ ] 核对离线装配与真实HA注册表/服务入口；`tests/unit/test_state_and_entities.py:349`、`tests/system/test_lifecycle.py:31`、`tests/system/test_lifecycle.py:239`。
- [ ] 区分已有可执行断言、本轮执行结果与真机验收；模型局限见 `tests/fixtures/pjctl_contract.json:25`。
