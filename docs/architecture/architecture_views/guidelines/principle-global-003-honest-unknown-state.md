---
project: ha-epson-ef-projector
type: development-principle
description: "可选读取失败不伪造新值，无读通路的状态明确为假定值。恢复数据不是当前设备读数，接受条件按实体分别说明。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-global-003
principle_scope: global
principle_category: architecture
---

# 未知值与假定状态如实表达

## 原则详细描述

可选读取失败不伪造新值，无读通路的状态明确为假定值。恢复数据不是当前设备读数，接受条件按实体分别说明。

## 为什么要这样

便利读、强状态探针和 write-only 实体采用不同失败契约，不能统一解释为 false 或离线。证据：`custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:381`、`custom_components/epson_ef/switch.py:133`。

## 适用范围

协议读取、协调器快照、各实体与设备验证脚本。

## 规则

- 失败的可选读取返回空 patch 并结转旧字段；底层 request 和 get_light_time 仍会抛错。证据：`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/api.py:371`、`custom_components/epson_ef/api.py:503`。
- 恢复规则分开写：开关只认 on/off，模式检查选项，部分 number 仅做数值转换，不能宣称统一范围或有限性校验。证据：`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/select.py:114`、`custom_components/epson_ef/number.py:322`。
- write-only 写成功后才更新本地值；工具无法确认状态应失败，不能当待机继续盲切换。证据：`custom_components/epson_ef/switch.py:137`、`tools/verify_full.py:31`、`tools/verify_full.py:44`。

## 反模式 / 禁止项

把未知强制转为 off、把恢复值当实时测量，或将所有读失败都描述成 None。证据：`custom_components/epson_ef/api.py:258`、`tools/verify_full.py:31`。

## 修改检查清单

- [ ] 核对零值、未知、失败不提交和恢复输入边界；分别使用离线行为用例与真实 HA 生命周期用例。证据：`tests/unit/test_entity_behaviors.py:1`、`tests/system/test_lifecycle.py:1`。
