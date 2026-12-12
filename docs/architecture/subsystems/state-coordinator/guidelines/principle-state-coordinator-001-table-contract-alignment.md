---
project: "ha-epson-ef-projector"
type: development-principle
description: "冻结具名描述承载实体键、固件命令、选项与语义动作。消费者按字段读取，修改目录时同步API计划、平台装配及翻译，不能退回位置元组宽度契约。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-state-coordinator-001
principle_scope: module
principle_category: 架构
---

# 保持具名目录与全部消费者契约一致


## 原则详细描述

六类描述均冻结、slots、仅关键词构造；tuple只是容器，不是字段位置协议。key贯穿API缓存投影、实体后缀和translation_key。证据：`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/api.py:490`、`custom_components/epson_ef/select.py:49`。

## 为什么要这样

多个消费者共享同一声明，单侧扩字段或改键会漂移；按名读取能移除位置解包宽度依赖，但不能自动保证翻译及标识正确。证据：`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/switch.py:59`、`tests/unit/test_const_contract.py:59`。

## 适用范围

const目录及其API/平台消费者；本模块数据结构不产生独立领域服务或数据库。证据：`custom_components/epson_ef/const.py:9`、`custom_components/epson_ef/coordinator.py:26`。

## 规则

- 按字段消费get_command、key、options和action，不按位置解包；新增声明联动消费者。证据：`custom_components/epson_ef/api.py:410`、`custom_components/epson_ef/api.py:490`。
- 将装配目录与选项表分开计数：五份装配目录共25实体，四个光效项只是一个实体的选项。证据：`custom_components/epson_ef/const.py:100`、`custom_components/epson_ef/const.py:241`、`custom_components/epson_ef/const.py:349`。
- 数值常量是具体层的声明，不自动形成所有API/恢复入口的范围校验。证据：`custom_components/epson_ef/const.py:176`、`custom_components/epson_ef/api.py:570`、`custom_components/epson_ef/number.py:81`。

## 反模式 / 禁止项

只扩元组宽度测试、改key却漏翻译/清理，或把tuple容器误称现行位置描述。证据：`custom_components/epson_ef/const.py:17`、`tests/unit/test_const_contract.py:52`、`tests/unit/test_const_contract.py:59`。

## 修改检查清单

- [ ] 核对字段、目录、稳定键和翻译消费者；现有契约断言在 `tests/unit/test_const_contract.py:36`。
- [ ] 核对API去重计划与平台实际按字段读取；`custom_components/epson_ef/api.py:490`、`custom_components/epson_ef/select.py:49`。

沿用先前跳过独立评审的决定；本轮为生成者源码核对，未经独立验证。
