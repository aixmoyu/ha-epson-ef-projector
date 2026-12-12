---
project: ha-epson-ef-projector
type: development-principle
id: principle-entry-core-001
description: "新增、setup与重配不是同一身份规则。配置前验证产品和重复，重配已知设备时把serial缺失与不同分开；setup可暂时沿用已保存serial。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
principle_scope: module
principle_category: 架构
---

# 按入口语义执行产品、重复和身份门控

## 原则详细描述

user读取产品，产品非None才尝试serial并按serial或地址建立unique_id，再去重；reconfigure已知serial时缺失报cannot_identify、不同报wrong_device。setup只在expected/discovered都存在且不同才拒绝。证据：`custom_components/epson_ef/config_flow.py:41`、`custom_components/epson_ef/config_flow.py:97`、`custom_components/epson_ef/__init__.py:94`。

## 为什么要这样

地址可变而设备身份需连续；重配主动变更连接位置时需要确认已知设备，日常setup不能因serial暂不可读就丢弃已知身份。代码明确分支，不应将“产品名相同”当设备一致。证据：`custom_components/epson_ef/config_flow.py:102`、`custom_components/epson_ef/__init__.py:101`。

## 适用范围

本模块user/reconfigure与setup身份流程；不引入产品型号白名单或地址规范化的额外事实，当前仅检查产品非None与精确host/port。证据：`custom_components/epson_ef/config_flow.py:51`、`custom_components/epson_ef/__init__.py:58`。

## 规则

- 去重排除自身与SOURCE_IGNORE，先地址再可用serial；`custom_components/epson_ef/__init__.py:46`。
- 重配确认身份、检查重复后才manager更新；changed且无监听才显式reload；`custom_components/epson_ef/config_flow.py:97`、`custom_components/epson_ef/config_flow.py:120`。
- API临时探测在finally关闭，不把EpsonApiError当配置成功；`custom_components/epson_ef/config_flow.py:43`、`custom_components/epson_ef/config_flow.py:89`。

## 反模式 / 禁止项

把setup沿用expected推广成重配可不确认，或把重配缺失serial的拒绝规则推广成所有setup都失败；按地址相似/产品名相同跳过身份检查。分支依据：`custom_components/epson_ef/__init__.py:97`、`custom_components/epson_ef/config_flow.py:102`。

## 修改检查清单

- [ ] 核对user、缺失serial、wrong_device、重复和重配成功；`tests/system/test_config_flow.py:16`、`tests/system/test_config_flow.py:36`、`tests/system/test_config_flow.py:46`。
- [ ] 核对无serial固定初始地址与setup重复/不同设备；`tests/system/test_identity.py:100`、`tests/system/test_identity.py:117`。定义ST不表示本轮已执行。
