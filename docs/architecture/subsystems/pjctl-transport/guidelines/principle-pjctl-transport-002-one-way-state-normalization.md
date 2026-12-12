---
project: "ha-epson-ef-projector"
type: development-principle
description: "产品探活和灯时分别表达活性与引擎状态。确认循环使用总预算，可选读的阻塞信号只有前台产品探活成功才清除。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-pjctl-transport-002
principle_scope: module
principle_category: 架构
---

# 结合探活上下文解释电源与阻塞


## 原则详细描述

产品探活超时归不可达；产品成功后灯时已处理的超时/断连/FAIL归off，成功但数字无效仍on；其他协议错误不统一伪装待机。证据：`custom_components/epson_ef/api.py:273`、`custom_components/epson_ef/api.py:294`。

## 为什么要这样

固件cmdlock覆盖Binder；客户端超时不能取消服务端调用。slow超时后继续发送可选读会积压，前台成功探活才成为恢复读取的依据。证据：`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:509`。

## 适用范围

probe_state、wait_for_state及协调器对慢读信号的消费；详见[模块设计](../module_design.md)。

## 规则

- 不从任意get_raw失败推导设备已关机；归一只在明确电源探针上下文发生。证据：`custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:381`。
- verify=False取消的是灯时逻辑FAIL重查，不取消request内部401重试。证据：`custom_components/epson_ef/api.py:205`、`custom_components/epson_ef/api.py:294`。
- 确认HTTP/重试用剩余预算wait_for包裹；API默认10s与HA传45s分别说明，初始probe/按键/刷新在外。证据：`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:159`。
- read_slow_state超时/不可达置阻塞标记，协调器停批；普通get_product_name成功本身不清该标记，清除发生在probe_state。证据：`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:336`、`custom_components/epson_ef/coordinator.py:228`。

## 反模式 / 禁止项

把客户端任务分离称固件隔离，或把开关机整个动作称硬45s；这超出服务端锁和媒体调用顺序的证据。证据：`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/media_player.py:174`。

## 修改检查清单

- [ ] 核对产品错误、灯时失败、确认预算及取消分支；当前入口 `custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:318`。
- [ ] 核对停批和前台探活解禁配对，避免仅空patch后继续排队；`custom_components/epson_ef/coordinator.py:228`。

本轮为生成者源码核对，沿用先前跳过独立评审的决定；未经独立验证。
