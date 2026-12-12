---
project: "ha-epson-ef-projector"
type: development-principle
description: "常量保存已验证参数、未确认映射与被推翻结论。命名和SUCCESS不证明可见效果，曝光目录也不能充当所有低层写入口的安全白名单。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-state-coordinator-004
principle_scope: module
principle_category: 架构
---

# 按实测等级维护固件常量与曝光


## 原则详细描述

const中的对焦旧步长假设、启动模式/色温未知映射及按钮曝光条件必须保留。后续改动以相应实测注释为源，不用旧知识库或名称补语义。证据：`custom_components/epson_ef/const.py:89`、`custom_components/epson_ef/const.py:137`、`custom_components/epson_ef/const.py:189`。

## 为什么要这样

固定±10的旧算法曾不能到达远目标；部分按钮会写几何/标定，SUCCESS只证明通路或接受。当前固定暂停0.45s已明确不是连续稳态检测。证据：`custom_components/epson_ef/const.py:189`、`custom_components/epson_ef/const.py:213`、`custom_components/epson_ef/const.py:315`。

## 适用范围

const、消费它的API/平台、工具及文档；本原则不冒充所有设备/固件已验证保证。

## 规则

- 保留被推翻结论并注明更正；例如对焦换向首步±10，同向后续±1。证据：`custom_components/epson_ef/const.py:189`。
- 立即刷新关机、氛围kind255、ESCVP工厂写没有专用typed操作；raw仍可旁路，set_ambient_mode也不拒绝11，不能泛称全局禁用。证据：`custom_components/epson_ef/const.py:98`、`custom_components/epson_ef/const.py:228`、`custom_components/epson_ef/api.py:604`、`custom_components/epson_ef/api.py:613`、`custom_components/epson_ef/services.py:72`。
- 氛围kind9的亮度值255与首token kind255恢复出厂分开；范围常量不是通用校验器。证据：`custom_components/epson_ef/const.py:228`、`custom_components/epson_ef/api.py:594`。
- 45s仅HA确认预算，不是所有设备唤醒耗时承诺；8s取消也不保证固件cmdlock解除。证据：`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/const.py:377`。

## 反模式 / 禁止项

从名称猜测启动模式/色温标签，或把保留工具方法等同HA实体曝光。证据：`custom_components/epson_ef/const.py:89`、`custom_components/epson_ef/const.py:137`、`custom_components/epson_ef/const.py:345`。

## 修改检查清单

- [ ] 先核对对应实测注释及危险变体，再扩语义和实体目录；`custom_components/epson_ef/const.py:315`。
- [ ] 分别核对UI声明、API编码/校验及raw旁路，保留未知项；`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/api.py:641`、`custom_components/epson_ef/services.py:64`。

沿用先前跳过独立评审的决定；本轮为生成者源码核对，未经独立验证。
