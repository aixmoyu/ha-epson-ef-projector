---
project: "ha-epson-ef-projector"
type: adr
description: "具名设置、按钮和慢读描述集中固件编码，实体成功后由协调器发布。通用request保留给原始服务；安全曝光限制不等于全局白名单。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
id: ADR-pjctl-transport-003
status: accepted
title: "集中语义编码并保留显式原始旁路"
date: 2026-12-12
date_kind: reconstruction
code_refs:
  - custom_components/epson_ef/api.py:403
  - custom_components/epson_ef/api.py:410
  - custom_components/epson_ef/api.py:473
  - custom_components/epson_ef/api.py:503
---

# ADR-003: 集中语义编码并保留显式原始旁路

## 状态

accepted。保留原ID和状态；date为本轮知识重建日期，不推断原始决策发生日。


## 1. 背景

实体、协调器和工具复用同一固件命令体系；分散拼payload会使参数、子索引和解码漂移。当前API接受具名设置/按钮并构造去重慢读计划，仍允许管理员原始请求。证据：`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/api.py:410`、`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/services.py:72`。

## 2. 决策驱动因素

1. 参数编码单点：平台传定义或语义值，API统一token-count与具体命令。证据：`custom_components/epson_ef/api.py:196`、`custom_components/epson_ef/button.py:53`。
2. 读取去重：同command/params的一次结果服务多个目标，避免重复HTTP。证据：`custom_components/epson_ef/api.py:473`。
3. 保留排障能力但明确旁路：raw服务不参加语义锁及状态提交。证据：`custom_components/epson_ef/services.py:64`。

## 3. 候选方案

以下取舍从现有调用结构重建，不冒充历史会议记录。

|方案|简述|优点|缺点与风险|
|-|-|-|-|
|A（现行）|语义方法/声明计划＋显式raw旁路|编码复用，平台与调度职责分离|调用者需理解保留方法和raw可绕过保护|
|B|各平台自行拼命令和解码|局部新增直接|token-count、值域、子索引和快照投影容易散落|

A实际由 `custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/api.py:473` 实现；B仅作替代结构比较。

## 4. 决策结果

采用A。set_setting校验声明选项或0/1，press_button分派语义动作，SlowRead集中command/params与多目标投影；单项slow超时/不可达产生阻塞信号，由协调器停批。API不自动提交HA快照，成功后由平台/协调器发布。证据：`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/api.py:503`、`custom_components/epson_ef/coordinator.py:228`、`custom_components/epson_ef/number.py:239`。

### 4.1 实施要点

- 危险typed变体不专门实现：刷新立即关机、氛围kind255及ESCVP工厂写；但request仍可透传，set_ambient_mode也不拒绝11，不能声称所有危险值均被拦截。证据：`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/api.py:604`、`custom_components/epson_ef/api.py:613`、`custom_components/epson_ef/api.py:671`。
- 保留工具方法不等于HA实体曝光或已确认可见效果；geometry_reset与auto_contrast有明确边界。证据：`custom_components/epson_ef/api.py:833`、`custom_components/epson_ef/api.py:847`。
- [待确认: 本模块之外调用方是否需要兼容整包读取的相同停批策略。] 当前整包读取仍逐项便利读，未采用read_slow_state信号。证据：`custom_components/epson_ef/api.py:428`、`custom_components/epson_ef/api.py:534`。

## 备注

本页依据当前代码重建，沿用先前跳过独立评审的决定，未经独立验证。与[模块设计](../module_design.md)、[边界](../boundaries.md)及[风险](../risk.md)配套阅读。
