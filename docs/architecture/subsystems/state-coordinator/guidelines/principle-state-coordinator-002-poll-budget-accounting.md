---
project: "ha-epson-ef-projector"
type: development-principle
description: "快轮不等待整批可选读，后台有预算、游标和关闭路径。批预算取消、单项超时阻塞标记与固件Binder执行属于不同边界，不能互相替代。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: principle-state-coordinator-002
principle_scope: module
principle_category: 架构
---

# 区分批预算、单项停批与固件执行


## 原则详细描述

诊断create_task独立运行，8s批预算、2s每POST尝试、0.2s让步；cursor/remaining先于await推进。超时单项不应使后项永远饥饿。证据：`custom_components/epson_ef/coordinator.py:202`、`custom_components/epson_ef/coordinator.py:215`、`custom_components/epson_ef/const.py:380`。

## 为什么要这样

固件cmdlock覆盖Binder，客户端取消不能撤销设备执行。API遇单项超时/断连置阻塞标记，协调器立即停批，成功前台产品探活后恢复；task拆分只解耦客户端等待。证据：`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:509`、`custom_components/epson_ef/coordinator.py:228`。

## 适用范围

快轮/诊断调度、API信号消费与生命周期；不对设备吞吐或最大恢复时长作承诺。证据：`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/const.py:377`。

## 规则

- 读前推进游标；patch发布前检查代际和stopping，合并按批起点revision。证据：`custom_components/epson_ef/coordinator.py:218`、`custom_components/epson_ef/coordinator.py:230`。
- 8s外层预算取消不等于EpsonApiTimeout分支，不保证置slow_read_blocked，也不证明Binder停止。证据：`custom_components/epson_ef/coordinator.py:215`、`custom_components/epson_ef/api.py:509`。
- 换代可立即清当前指针，但所有未结束任务仍在集合，done后移除；关闭取消并gather集合再关API。证据：`custom_components/epson_ef/coordinator.py:184`、`custom_components/epson_ef/coordinator.py:207`、`custom_components/epson_ef/coordinator.py:248`、`custom_components/epson_ef/__init__.py:333`。

## 反模式 / 禁止项

快轮await全计划、只跟踪新任务漏掉取消中旧任务、把批取消当成设备锁已释放。对应当前约束：`custom_components/epson_ef/coordinator.py:173`、`custom_components/epson_ef/coordinator.py:248`、`custom_components/epson_ef/const.py:377`。

## 修改检查清单

- [ ] 核对单项超时与批预算两条路径、游标及remaining；`custom_components/epson_ef/coordinator.py:210`。
- [ ] 核对generation/stopping分别阻止旧结果，指针清理不影响新任务；`custom_components/epson_ef/coordinator.py:230`、`custom_components/epson_ef/coordinator.py:242`。

沿用先前跳过独立评审的决定；本轮为生成者源码核对，未经独立验证。
