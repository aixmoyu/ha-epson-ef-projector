---
project: ha-epson-ef-projector
type: adr
description: "选择 A：同一 focus 锁覆盖定位；独立 OFF 任务与 shield 抵御重复取消，停止未确认立即失败。 容差内返回实测位置；不可读返回 None；尝试耗尽仍超容差抛 EpsonApiCommandFailed。OFF 后固定暂停0.45s，不是检测连续两次读数稳定。自动对焦只锁住通知发送，不等待物理完成。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-global-006
status: accepted
title: "绝对对焦采用连续运动与位置读回闭环"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/const.py:186
  - custom_components/epson_ef/const.py:213
  - custom_components/epson_ef/api.py:423
  - custom_components/epson_ef/api.py:735
  - custom_components/epson_ef/api.py:754
  - custom_components/epson_ef/api.py:777
  - custom_components/epson_ef/api.py:803
  - custom_components/epson_ef/number.py:226
---

# ADR-006: 绝对对焦采用连续运动与位置读回闭环

## 状态

accepted。日期为本次代码重建日期；方案比较是依据当前约束的分析，不声称存在已核实的历史评选会议。

## 1. 背景

固定步数换算不符合实测换向首步与同向后续步长。当前用 MIN/MAX 连续运动、OFF 与位置回读逼近目标。 证据：`custom_components/epson_ef/const.py:186`、`custom_components/epson_ef/const.py:213`、`custom_components/epson_ef/api.py:423`、`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:777`、`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/number.py:226`。

## 2. 决策驱动因素

完整定位互斥；每次起动尝试都进入停止清理；有限次数后不得把明显未收敛当成功。 证据：`custom_components/epson_ef/const.py:186`、`custom_components/epson_ef/const.py:213`、`custom_components/epson_ef/api.py:423`、`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:777`、`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/number.py:226`。

## 3. 候选方案

|方案|优点|代价与风险|
|-|-|-|
|A：限幅时长脉冲 + OFF + POS 闭环|当前实现按误差修正，并显式处理取消和未收敛|速度和停稳仍依赖设备；网络不可达不能证明停止|
|B：按固定每步位移换算 INC/DEC 次数|计算简单|与代码保留的实测修正不符，远距离可能无法到达；被取代|

## 4. 决策结果

选择 A：同一 focus 锁覆盖定位；独立 OFF 任务与 shield 抵御重复取消，停止未确认立即失败。 证据：`custom_components/epson_ef/const.py:186`、`custom_components/epson_ef/const.py:213`、`custom_components/epson_ef/api.py:423`、`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:777`、`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/number.py:226`。

### 4.1 实施要点

容差内返回实测位置；不可读返回 None；尝试耗尽仍超容差抛 EpsonApiCommandFailed。OFF 后固定暂停0.45s，不是检测连续两次读数稳定。自动对焦只锁住通知发送，不等待物理完成。 证据：`custom_components/epson_ef/const.py:186`、`custom_components/epson_ef/const.py:213`、`custom_components/epson_ef/api.py:423`、`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:777`、`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/number.py:226`。

## 备注

本页由代码重建，未执行新的独立 A2 评审；实现与验证边界见[全局风险](../risk.md)。
