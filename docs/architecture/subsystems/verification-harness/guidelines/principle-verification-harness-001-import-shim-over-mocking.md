---
project: ha-epson-ef-projector
type: development-principle
id: principle-verification-harness-001
description: "UT 使用伪包和 AST 加载保持轻量，并以独立协议模型补充反向判据。真实 HA ST 另起进程验证框架契约，三类证据必须保留各自边界。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
principle_scope: module
principle_category: 验证治理
---

# 复用生产逻辑并隔离真实 HA 验证

## 原则详细描述

生产 API/实体/协调器仍执行真实逻辑，UT 只用伪包、AST 和必要 HA 接口替身隔离宿主依赖；独立模型经真实 HTTP 提供命令/状态判据，ST 另外加载真实 HA。证据：`tests/unit/test_api.py:22`、`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_entity_behaviors.py:21`、`tests/system/conftest.py:65`。

## 为什么要这样

替身能控制故障交错，但不能证明框架注册表/权限/生命周期语义；真实HA又不能容忍UT的sys.modules替身污染，因此工作流分进程采集。独立模型不从集成导入，避免常量拼错也被自身判据接受。证据：`tests/system/conftest.py:1`、`.github/workflows/tests.yml:48`、`tests/support/projector.py:1`。

## 适用范围

本模块的UT、真实HTTP参考测试、真实HA ST与CI；不是生产端引入新抽象层的要求。加载边界见 `tests/unit/test_state_and_entities.py:112`、`tests/system/conftest.py:65`。

## 规则

- 保留精确分支的FakeSession，协议行为扩展同时核对独立参考服务器；`tests/unit/test_api.py:63`、`tests/unit/test_protocol_reference.py:56`。
- 说明AST替换范围和四个身份helper抽取范围；完整装配用ST；`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_review_fixes.py:344`、`tests/system/test_lifecycle.py:31`。
- UT/ST分进程，HA版本/夹具匹配清单；`.github/workflows/tests.yml:31`、`.github/workflows/tests.yml:48`。

## 反模式 / 禁止项

把UT替身、真实HTTP、真实HA或真实硬件互相替代；从生产定义生成独立oracle；在同一测试进程混入离线伪包。反例边界依据：`tests/support/projector.py:1`、`tests/system/conftest.py:3`、`tests/fixtures/pjctl_contract.json:25`。

## 修改检查清单

- [ ] 核对导入改写与实际调用，不把抽取helper称为完整setup；`tests/unit/test_review_fixes.py:344`。
- [ ] 检查独立契约来源和ST隔离，报告实际执行层级；`tests/fixtures/pjctl_contract.json:24`、`.github/workflows/tests.yml:48`。
