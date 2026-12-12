---
project: ha-epson-ef-projector
type: development-principle
id: principle-verification-harness-003
description: "诊断默认只读，盲电源键必须显式启用。硬件 smoke 复用生产 API，未知状态不转 off，模式未知不写兜底，并以 JSON 和退出码报告确认及恢复尝试。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
principle_scope: module
principle_category: 验证治理
---

# 设备工具复用协议并显式控制副作用

## 原则详细描述

工具通过load_api加载无HA依赖的生产协议层，主机来自argv/EPSON_HOST且端口可配置。diagnose只读GET默认路径与显式toggle分开；verify有HOME、同值模式写和电源回环，初态恢复仅尽力。证据：`tools/verify_full.py:21`、`tools/diagnose_state.py:43`、`tools/diagnose_state.py:64`、`tools/verify_full.py:55`。

## 为什么要这样

未知电源状态不能授权盲切换；NOTIFY ACK只证明请求接受，不等于设备作用完成。模式读取失败不能发明"0"，恢复也会受网络或设备状态影响。证据：`tools/verify_full.py:31`、`tools/verify_full.py:44`、`tools/verify_full.py:79`、`tools/verify_full.py:83`、`tools/verify_full.py:108`。

## 适用范围

人工真机工具及其行为回归，不把独立测试服务器当生产协议实现。实际工具加载生产API，模型只为测试提供判据；见 `tools/verify_full.py:21`、`tests/unit/test_verification_tool.py:13`。

## 规则

- 地址缺失退出，主机/端口和toggle明确解析；`tools/diagnose_state.py:64`、`tools/verify_full.py:133`。
- 诊断timeout/unavailable停批，verify重试耗尽抛错而非off；`tools/diagnose_state.py:54`、`tools/verify_full.py:31`。
- 模式未知跳过写，电源切换确认，finally恢复尝试并关闭API；`tools/verify_full.py:44`、`tools/verify_full.py:83`、`tools/verify_full.py:108`。
- JSON和失败退出码对应检查结果，同时保留异常可能直接退出的边界；`tools/diagnose_state.py:58`、`tools/verify_full.py:124`。

## 反模式 / 禁止项

把工具名full当作35实体或HA生命周期全验收，把ACK当画面/物理动作完成，把恢复尝试写成保证。边界依据：`tools/verify_full.py:4`、`tools/verify_full.py:99`、`tools/verify_full.py:114`。

## 修改检查清单

- [ ] 保持默认只读、未知状态不切换、模式未知不写；`tests/unit/test_verification_tool.py:27`、`tests/unit/test_verification_tool.py:53`、`tests/unit/test_verification_tool.py:112`。
- [ ] 检查成功/失败恢复、JSON和0/1退出；`tests/unit/test_verification_tool.py:39`、`tests/unit/test_verification_tool.py:67`、`tests/unit/test_verification_tool.py:88`。
