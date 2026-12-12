---
project: ha-epson-ef-projector
type: adr
id: ADR-verification-harness-001
description: "UT仍用伪包/AST复用生产实现，独立HTTP模型验证协议与状态。真实HA ST另起进程覆盖框架契约，替身不是唯一验证环境。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
status: accepted
title: "保留轻量生产加载并以真实 HA 独立进程补充"
date: 2026-12-12
date_kind: reconstruction
code_refs:
- tests/unit/test_api.py:22
- tests/unit/test_state_and_entities.py:112
- tests/system/conftest.py:1
- .github/workflows/tests.yml:48
---

# ADR-001: 保留轻量生产加载并以真实 HA 独立进程补充

## 状态

accepted，保留原ID与状态。日期为本次重建日期，不声称核实原始决策时间；候选比较是基于当前代码约束的恢复分析。

## 1. 背景

生产装配根导入HA，但协议客户端应独立使用；UT通过伪包绕开装配、AST替换宿主依赖。框架服务/注册表语义需要真实HA，因此新增ST与离线测试分进程。证据：`tests/unit/test_api.py:22`、`tests/unit/test_state_and_entities.py:112`、`tests/system/conftest.py:1`。

约束是复用真实生产逻辑、保持精确故障输入，同时阻止sys.modules替身污染ST；独立设备模型不导入集成。证据：`tests/unit/test_review_fixes.py:344`、`tests/support/projector.py:1`、`.github/workflows/tests.yml:48`。

## 2. 决策驱动因素

1. 低成本执行协议/实体分支，同时保留可控响应；`tests/unit/test_api.py:63`、`tests/unit/test_state_and_entities.py:112`。
2. 实际框架权限、生命周期和持久化契约；`tests/system/test_lifecycle.py:81`、`tests/system/test_lifecycle.py:162`、`tests/system/test_lifecycle.py:434`。
3. 独立命令/状态判据和进程隔离；`tests/support/projector.py:1`、`.github/workflows/tests.yml:48`。

## 3. 候选方案

下表不是已核实的历史评选过程。

|方案|简述|优点|代价/风险|
|-|-|-|-|
|A（现行）|伪包/AST UT＋独立真实HTTP模型＋分进程真实HA ST|兼顾精确分支与真实框架契约|多层夹具和匹配HA环境均需维护，模型仍有限|
|B|仅保留轻量替身UT|环境简单|无法检出仅真实HA出现的装配/权限/注册表问题|
|C|全部测试均依赖真实HA|导入路径统一|增加全部分支测试的宿主依赖，也不自动增加真机证据|

## 4. 决策结果

当前结构为A，证据是UT加载器、独立HTTP参考测试及双HA工作流；不声称这些代码已在本生成任务执行。见 `tests/unit/test_state_and_entities.py:112`、`tests/unit/test_protocol_reference.py:56`、`.github/workflows/tests.yml:31`。

### 4.1 实施要点

- 保留helper抽取边界，完整入口由真实HA路径测试；`tests/unit/test_review_fixes.py:344`、`tests/system/conftest.py:65`。
- UT/ST分进程且分别采集数据，显式合并；`.github/workflows/tests.yml:48`。
- 模型/真实HA不替代设备物理观察；`tests/fixtures/pjctl_contract.json:25`、`tests/system/conftest.py:41`。

## 备注

见[模块设计](../module_design.md)、[风险](../risk.md)。本次重生成不构成新的独立评审或运行通过记录。
