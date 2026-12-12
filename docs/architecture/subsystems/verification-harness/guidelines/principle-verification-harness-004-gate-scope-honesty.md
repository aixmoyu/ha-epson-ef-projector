---
project: ha-epson-ef-projector
type: development-principle
id: principle-verification-harness-004
description: "CI完整lint、离线回归、9项定向变异和双HA ST各有明确范围。覆盖率采集分支但95%阈值针对合并报告总指标，JSON先保存、原始数据保留，门禁配置不能替代执行证据。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
principle_scope: module
principle_category: 验证治理
---

# 按实际环境、指标和证据陈述门禁

## 原则详细描述

test job在Python3.13运行完整F/E9、UT和定向变异；system job在双HA矩阵分进程采UT/ST并合并。必须区分静态定义、实际执行及现场验收，不因某项绿色推导全部层级通过。证据：`.github/workflows/tests.yml:18`、`.github/workflows/tests.yml:31`、`.github/workflows/tests.yml:48`。

## 为什么要这样

方法数不是覆盖率，定向9项不是全项目变异率；启用branch采集后的95%是语句与分支机会合并总指标，不能改写为单独分支95%。先保存JSON再阈值检查并保留原始采集数据，有利于失败时核对；前置失败仍可能缺证据。证据：`tools/check_mutations.py:19`、`.coveragerc:2`、`.coveragerc:9`、`.github/workflows/tests.yml:56`。

## 适用范围

本模块测试报告、CI配置、覆盖率与artifact说明及设备观察记录。CI入口与上传列表见 `.github/workflows/tests.yml:7`、`.github/workflows/tests.yml:66`。

## 规则

- lint目录明确列生产、tests、tests/system、tests/support、tools，规则只有F/E9；`.github/workflows/tests.yml:19`。
- 维护双HA依赖，UT/ST分进程；`.github/workflows/tests.yml:31`、`.github/workflows/tests.yml:48`。
- 只合并指定coverage-ut/st并--keep；JSON --fail-under=0先保存，report才执行95总指标；`.github/workflows/tests.yml:56`、`.coveragerc:9`。
- 变异仅真实断言失败记检出，导入/超时不是通过；工具结果与物理观察分开；`tools/check_mutations.py:118`、`tools/verify_full.py:79`。

## 反模式 / 禁止项

继续声称CI不装HA或不lint工具；把静态209/23当实际通过数；把95总度或9个哨兵扩大为全面覆盖；在没有运行证据时补写全部通过。指标和范围依据：`.github/workflows/tests.yml:19`、`.github/workflows/tests.yml:47`、`.coveragerc:9`、`tools/check_mutations.py:19`。

## 修改检查清单

- [ ] 报告运行环境、实际命令、失败/跳过与证据缺口；`tests/unit/test_static.py:13`、`.github/workflows/tests.yml:48`。
- [ ] 保留原始数据、JSON先保存和always上传语义；核对超时及依赖漂移；`.github/workflows/tests.yml:56`、`.github/workflows/tests.yml:60`、`tools/check_mutations.py:77`、`requirements-dev.txt:1`。
