---
project: "ha-epson-ef-projector"
type: development-principle
description: "失败字段结转，字段修订保护读取开始之后的本地提交。成功发布、健康与新鲜度分别表达，恢复仅补缺失，不把最后已知值称为实时值。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-state-coordinator-003
principle_scope: module
principle_category: 架构
---

# 保留最后已知值并限制一致性承诺


## 原则详细描述

复制快照基于最新data；字段版本<=读取起点才接受该读取，等于仍可校准，严格大于才保护本地新提交。只复制根与settings/diag，不宣称通用深拷贝。证据：`custom_components/epson_ef/coordinator.py:61`。

## 为什么要这样

快轮和后台读都可能早于实体写开始，旧结果应保留成功写入字段；后续新读仍须能反映设备外部变化，不能永久乐观覆盖。证据：`custom_components/epson_ef/coordinator.py:149`、`custom_components/epson_ef/coordinator.py:203`、`custom_components/epson_ef/coordinator.py:75`。

## 适用范围

root/settings/diag、统一commit及restore；不可读状态仍归平台，不建立设备事务。证据：`custom_components/epson_ef/coordinator.py:26`、`custom_components/epson_ef/coordinator.py:86`。

## 规则

- commit同步记版本/复制发布/通知，不调用健康更新；非空settings或diag均置due，空分区/root-only不触发该条件。证据：`custom_components/epson_ef/coordinator.py:93`、`custom_components/epson_ef/coordinator.py:105`。
- restore仅在key缺失时提交，不覆盖已有键，即使其值无效；不承担数值有限性/范围校验。证据：`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/number.py:81`。
- 可选失败保留值，无统一TTL/来源标签；灯时measured_at或待机stale提示不能泛化到所有property。证据：`custom_components/epson_ef/coordinator.py:164`、`custom_components/epson_ef/sensor.py:57`。

## 反模式 / 禁止项

原地改共享字典、用commit将设备标在线、将<=误改成<、把恢复值或结转值冒充设备实时读数。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:93`、`custom_components/epson_ef/coordinator.py:118`。

## 修改检查清单

- [ ] 核对同版本起点仍接受新读、旧读不覆盖新写、diag-only due；已有条件断言为 `tests/unit/test_coordinator_conditions.py:18`、`tests/unit/test_coordinator_conditions.py:31`。
- [ ] 核对媒体/传感器/数值的同源属性及恢复竞争，而非只检查写实体自身；`custom_components/epson_ef/media_player.py:87`、`custom_components/epson_ef/number.py:95`。

沿用先前跳过独立评审的决定；本轮为生成者源码核对，未经独立验证。
