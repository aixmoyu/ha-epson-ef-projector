---
project: ha-epson-ef-projector
type: adr
id: ADR-verification-harness-003
description: "多个离线测试仍各自建立伪包，部分夹具复用而未统一成公共加载工具。真实HA ST采用独立进程避开污染，设备工具共享load_api；重复bootstrap是现状而非长期推荐。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
status: accepted
title: "保留局部 bootstrap 并明确进程隔离与重复债务"
date: 2026-12-12
date_kind: reconstruction
code_refs:
- tests/unit/test_api.py:24
- tests/unit/test_const_contract.py:20
- tests/unit/test_state_and_entities.py:20
- tools/verify_full.py:21
- .github/workflows/tests.yml:48
---

# ADR-003: 保留局部 bootstrap 并明确进程隔离与重复债务

## 状态

accepted，保留原ID与状态。日期为本次代码现状重建，不声明原始决策日期或已核实的方案评选。

## 1. 背景

离线测试多个入口先检查sys.modules再建立epson_ef伪包，review_fixes复用实体夹具；设备诊断工具现复用verify_full.load_api。测试bootstrap仍未统一，ST因此另进程运行。证据：`tests/unit/test_api.py:24`、`tests/unit/test_const_contract.py:20`、`tests/unit/test_review_fixes.py:19`、`tools/diagnose_state.py:15`、`.github/workflows/tests.yml:48`。

核心问题是保持局部加载易读，同时处理进程全局导入状态和替身漂移；现行代码选择局部加载与部分复用。证据：`tests/unit/test_state_and_entities.py:112`、`tools/verify_full.py:21`。

## 2. 决策驱动因素

1. 协议可脱离HA装配根调用；`tests/unit/test_api.py:22`。
2. 保持实体/配置/身份替身适配边界显式；`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_review_fixes.py:344`、`tests/unit/test_review_fixes.py:523`。
3. ST必须使用真实HA而不能复用UT伪包进程；`tests/system/conftest.py:3`。

## 3. 候选方案

这是根据代码约束重建的比较，不声称已核实历史讨论。

|方案|简述|优点|代价/风险|
|-|-|-|-|
|A（现行）|局部bootstrap＋部分夹具/工具复用＋ST进程隔离|入口可就地阅读，保持现有加载方式|存在重复，UT内部导入顺序仍需维护|
|B|集中UT加载工具，ST继续独立|统一伪包/AST规则|需明确公共夹具接口、迁移入口；集中化不能代替ST隔离|

## 4. 决策结果

当前是A；本页记录现状，不把重复升级为长期推荐，也不声称代码证明A比B全面更优。设备工具共用load_api，UT内部仍有多处伪包。证据：`tools/diagnose_state.py:15`、`tools/verify_full.py:21`、`tests/unit/test_api.py:24`、`tests/unit/test_const_contract.py:20`。

### 4.1 实施要点

- 如后续统一加载，保留HA替换清单与helper范围；`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_review_fixes.py:344`。
- 继续分进程UT/ST采集，不能因加载器收敛就混跑；`.github/workflows/tests.yml:48`。
- 独立服务器不导入生产定义，避免统一夹具破坏独立判据；`tests/support/projector.py:1`。

## 备注

重复和环境漂移列于[模块风险](../risk.md)。本轮没有执行测试或新增独立评审。
