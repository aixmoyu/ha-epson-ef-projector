---
project: "ha-epson-ef-projector"
type: development-principle
description: "普通实体只表达已确认的语义动作，不实现危险typed操作变体。通用request及部分保留typed方法仍能旁路，不能写成全局固件命令白名单。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-pjctl-transport-003
principle_scope: module
principle_category: 架构
---

# 将曝光限制与底层能力边界分开


## 原则详细描述

刷新计时、氛围设置和测试图案使用专用格式；立即刷新关机、氛围kind255恢复出厂、ESCVP工厂写没有专用语义封装。raw仍可透传，set_ambient_mode本身也不拒绝11，实体目录限制仅覆盖实体曝光。证据：`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/api.py:604`、`custom_components/epson_ef/api.py:613`、`custom_components/epson_ef/api.py:671`。

## 为什么要这样

命令SUCCESS只证明请求通路或接受，未确认动作可能重写几何/标定。常量保留已验证与不可暴露范围，避免凭命名补写能力。证据：`custom_components/epson_ef/const.py:315`、`custom_components/epson_ef/const.py:325`。

## 适用范围

具名设置/按钮、专用API方法和调用它们的实体/工具；服务授权不代替固件参数白名单。证据：`custom_components/epson_ef/services.py:80`、`custom_components/epson_ef/services.py:97`。

## 规则

- 刷新定时器固定前缀0，不发送单token1的立即刷新关机变体。证据：`custom_components/epson_ef/api.py:671`。
- 氛围恢复出厂是首token kind255；亮度kind9的第二token255是正常最大亮度，两者不能混淆。证据：`custom_components/epson_ef/const.py:228`、`custom_components/epson_ef/api.py:594`。
- 实体光效目录只列3–6；底层set_ambient_mode接受int后透传，不能称已全局禁用11。证据：`custom_components/epson_ef/const.py:241`、`custom_components/epson_ef/api.py:604`。
- geometry_reset及auto_contrast保留工具能力，不等于当前有实体；后者可见效果尚未确认。证据：`custom_components/epson_ef/api.py:833`、`custom_components/epson_ef/api.py:847`。

## 反模式 / 禁止项

把HA管理员权限包装当成危险命令拦截器，或把所有typed写入都称有统一范围校验。证据：`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/api.py:641`。

## 修改检查清单

- [ ] 先读常量与API docstring中的实测/旧结论，再扩曝光；`custom_components/epson_ef/const.py:189`、`custom_components/epson_ef/const.py:315`。
- [ ] 核对语义封装、实体目录和raw旁路三层实际限制；`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/services.py:72`。

本轮为生成者源码核对，沿用先前跳过独立评审的决定；未经独立验证。
