---
project: "ha-epson-ef-projector"
type: development-principle
description: "便利读降级与底层异常分别表达，写失败让调用方感知。结构校验已包装，但不能将每种数字解码都描述成统一API错误。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-pjctl-transport-001
principle_scope: module
principle_category: 架构
---

# 按入口区分读取降级与写失败


## 原则详细描述

get_raw/get_setting等便利读捕获EpsonApiError并返回None；request/get_light_time保留上抛。request已将resultCode转换的TypeError/ValueError包装，但直接灯时数字仍ValueError。证据：`custom_components/epson_ef/api.py:228`、`custom_components/epson_ef/api.py:371`、`custom_components/epson_ef/api.py:381`。

## 为什么要这样

可选读无值可保留最后状态；写失败必须阻止调用方伪造成功。对焦耗尽未收敛同样是操作失败，不能用非None最终位置掩盖。证据：`custom_components/epson_ef/api.py:503`、`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/number.py:234`。

## 适用范围

协议客户端与直接消费者，入口责任见[模块边界](../boundaries.md)；不将某便利方法的行为扩展到所有读方法。

## 规则

- 请求先核对JSON对象、非null response类型和resultCode；不将坏响应伪造成0值。证据：`custom_components/epson_ef/api.py:218`。
- 单项slow失败返回空patch；超时/不可达还必须保留阻塞信号，由协调器停批。证据：`custom_components/epson_ef/api.py:509`、`custom_components/epson_ef/coordinator.py:228`。
- 写成功后才由消费者提交，API不自动发布HA快照。证据：`custom_components/epson_ef/number.py:234`。
- 原生参数/数值异常按入口处理，不承诺通用包装；get_light_output未捕获OverflowError。证据：`custom_components/epson_ef/api.py:377`、`custom_components/epson_ef/api.py:566`。

## 反模式 / 禁止项

把所有GET失败吞掉，或把None/最后测量位置当作写成功；这些做法违背直接灯时和对焦契约。证据：`custom_components/epson_ef/api.py:371`、`custom_components/epson_ef/api.py:803`。

## 修改检查清单

- [ ] 核对结构错误、命令FAIL、空值及数字异常的具体入口；相关断言为 `tests/unit/test_protocol_reference.py:188`。
- [ ] 核对失败不提交和未收敛报错；消费者为 `custom_components/epson_ef/number.py:234`。

本轮为生成者源码核对，沿用先前跳过独立评审的决定；未经独立验证。
