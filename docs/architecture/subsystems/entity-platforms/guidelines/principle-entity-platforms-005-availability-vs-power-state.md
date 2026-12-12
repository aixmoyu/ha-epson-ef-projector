---
project: ha-epson-ef-projector
type: development-principle
description: 默认可用性跟随协调器健康；媒体state映射on/off。按钮和连通性始终available，分别以执行错误和is_on表达故障。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-entity-platforms-005
principle_scope: module
principle_category: 工程
---

# 区分可用性与电源状态

## 原则详细描述

默认可用性跟随协调器健康；媒体state映射on/off。按钮和连通性始终available，分别以执行错误和is_on表达故障。

## 为什么要这样

连通性要能报告off，按钮保留明确错误入口；待机不是离线，available也不是命令成功。证据：`custom_components/epson_ef/entity.py:13`、`custom_components/epson_ef/binary_sensor.py:41`、`custom_components/epson_ef/button.py:47`。

## 适用范围

本模块公共基类与七个平台；跨模块接口见[模块设计](../module_design.md)，状态/锁归属以规则中的源码为准。

## 规则

- 电源新探测后按需盲切换，45s仅确认阶段，未确认刷新后抛错；`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/const.py:74`。
- property仅投影快照/健康，不增加探测；`custom_components/epson_ef/media_player.py:78`、`custom_components/epson_ef/binary_sensor.py:46`。

## 反模式 / 禁止项

把待机标离线、把按钮available当设备可达，或把目标乐观state当已确认状态。

## 修改检查清单

- [ ] 核对已达目标不翻转、失败探测不按键与在线恢复；`tests/unit/test_entity_behaviors.py:358`、`tests/unit/test_entity_behaviors.py:389`、`tests/system/test_lifecycle.py:217`。
- [ ] 区分已有可执行断言、本轮执行结果与真机验收；模型局限见 `tests/fixtures/pjctl_contract.json:25`。
