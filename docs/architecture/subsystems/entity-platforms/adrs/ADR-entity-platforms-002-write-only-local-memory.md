---
project: ha-epson-ef-projector
type: adr
description: 氛围与测试图案没有可靠回读，当前以RestoreEntity和assumed_state保留最后已知控制值。恢复校验按对象分别实现，不把数值float转换说成完整语义验证。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-entity-platforms-002
status: accepted
title: 无读通路能力保留本地恢复状态
date: '2026-12-09'
date_kind: reconstruction
code_refs:
- custom_components/epson_ef/switch.py:101
- custom_components/epson_ef/switch.py:172
- custom_components/epson_ef/select.py:114
- custom_components/epson_ef/number.py:322
- custom_components/epson_ef/media_player.py:68
---

# ADR-002: 无读通路能力保留本地恢复状态

## 状态

accepted。保留既有编号和状态；date为原重建日期，当前正文按本基线重新核对，不声称还原历史会议或原始决策日期。候选方案为基于代码约束的重建比较。

## 1. 背景

氛围读通路在固件实测注释中不可用，图案也没有状态查询；仅可保留成功控制结果。静音独立为本地恢复布尔属性，不代表媒体整个实体声明假定状态。

证据：`custom_components/epson_ef/switch.py:101`、`custom_components/epson_ef/switch.py:172`、`custom_components/epson_ef/select.py:114`、`custom_components/epson_ef/number.py:322`、`custom_components/epson_ef/media_player.py:68`。

## 2. 决策驱动因素

1. 不伪造实时回读；依据上述代码。
2. 保留可恢复已知操作结果；依据上述代码。
3. 写失败不翻转；恢复按值类型校验；依据上述代码。

## 3. 候选方案

|方案|优点|缺点与风险|定位|
|-|-|-|-|
|A：RestoreEntity及假定来源|可恢复已知结果，操作仍可用|外部控制可漂移；恢复记录未必可信|当前|
|B：始终未知|来源诚实、无需历史恢复|丢失已知控制结果和操作反馈|可选替代；不把伪造默认值混作同方案|

### Option A

A：RestoreEntity及假定来源：可恢复已知结果，操作仍可用；外部控制可漂移；恢复记录未必可信。

### Option B

B：始终未知：来源诚实、无需历史恢复；丢失已知控制结果和操作反馈。

## 4. 决策结果

采用A。开关恢复只收on/off，模式仅现选项；静音仅bool。数值恢复当前只float转换，finite/范围风险仍保留在[模块风险](../risk.md)。

### 4.1 实施要点

写成功后才更新本地值；无历史值时氛围/图案初始None、静音默认False。证据：`custom_components/epson_ef/switch.py:124`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/media_player.py:45`、`custom_components/epson_ef/media_player.py:68`、`custom_components/epson_ef/number.py:322`。

## 备注

本次为作者重生成而非独立评审，沿用用户跳过；未声明本轮测试或远端CI通过。真实HA服务/持久化有可执行入口，物理设备故障仍需独立验收。证据：`tests/system/test_lifecycle.py:239`、`tests/system/test_lifecycle.py:434`、`tests/fixtures/pjctl_contract.json:25`。
