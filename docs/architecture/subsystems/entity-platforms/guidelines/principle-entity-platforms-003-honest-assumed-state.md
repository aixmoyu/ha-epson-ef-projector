---
project: ha-epson-ef-projector
type: development-principle
description: 氛围与测试图案使用RestoreEntity/assumed_state，成功写入才更新。静音只恢复本地布尔属性，不能描述为整个媒体实体显式assumed。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-entity-platforms-003
principle_scope: module
principle_category: 工程
---

# 不可读能力表达最后已知状态

## 原则详细描述

氛围与测试图案使用RestoreEntity/assumed_state，成功写入才更新。静音只恢复本地布尔属性，不能描述为整个媒体实体显式assumed。

## 为什么要这样

没有可靠回读时，恢复/成功控制值不能证明遥控器操作后的设备状态；各历史值类型不同。证据：`custom_components/epson_ef/switch.py:101`、`custom_components/epson_ef/media_player.py:203`。

## 适用范围

本模块公共基类与七个平台；跨模块接口见[模块设计](../module_design.md)，状态/锁归属以规则中的源码为准。

## 规则

- 开关仅on/off、模式仅当前选项、静音仅bool；`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/switch.py:172`、`custom_components/epson_ef/select.py:114`、`custom_components/epson_ef/media_player.py:68`。
- 数值恢复当前仅float转换，finite/范围仍是风险，不得写成已全面验证；`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:143`、`custom_components/epson_ef/number.py:322`。
- 无历史值保留代码初始None/False；失败不翻转；`custom_components/epson_ef/switch.py:124`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/media_player.py:45`。

## 反模式 / 禁止项

伪造设备回读、把恢复当实时值，或把所有RestoreEntity描述为相同校验。

## 修改检查清单

- [ ] 核对各恢复分支、序列化Store入口及缺记录状态；`tests/unit/test_entity_behaviors.py:541`、`tests/unit/test_entity_behaviors.py:571`、`tests/unit/test_entity_behaviors.py:582`、`tests/unit/test_entity_behaviors.py:593`、`tests/system/test_lifecycle.py:434`。
- [ ] 区分已有可执行断言、本轮执行结果与真机验收；模型局限见 `tests/fixtures/pjctl_contract.json:25`。
