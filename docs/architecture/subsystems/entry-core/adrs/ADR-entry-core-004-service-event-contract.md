---
project: ha-epson-ef-projector
type: adr
id: ADR-entry-core-004
description: "send_key和raw_request使用HA管理员包装器，有user_id时受约束，无user_id按注释放行。raw保留任意命令并把request异常转事件，既无语义锁/快照提交也无请求关联或脱敏保证。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
status: accepted
title: "保留管理员原始服务和响应事件的显式边界"
date: 2026-12-12
date_kind: reconstruction
code_refs:
- custom_components/epson_ef/services.py:15
- custom_components/epson_ef/services.py:23
- custom_components/epson_ef/services.py:64
- custom_components/epson_ef/services.py:80
---

# ADR-004: 保留管理员原始服务和响应事件的显式边界

## 状态

accepted，保留ID/状态。日期为本次重建，不声称已核实原始方案讨论；候选只是当前代码约束的比较。

## 1. 背景

原始调试通道能发送改变标定/几何等固件状态的命令，代码采用async_register_admin_service，而不是普通实体控制权限。管理员授权和命令安全是两层问题，现行通道仍无白名单。证据：`custom_components/epson_ef/services.py:15`、`custom_components/epson_ef/services.py:80`。

目标通过registry所属已加载entry解析，不限制media_player域；省略目标选首API。无user_id自动化/脚本按注释放行，不可笼统写“任何调用必须携带管理员身份”。证据：`custom_components/epson_ef/services.py:18`、`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/services.py:39`。

## 2. 决策驱动因素

1. 保留任意协议排查能力，同时约束普通有身份用户；`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/services.py:80`。
2. 多项环境需明确路由，服务随末项卸载注销；`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/__init__.py:335`。
3. request结果/异常通过事件暴露，目标错误仍是服务异常；`custom_components/epson_ef/services.py:66`、`custom_components/epson_ef/services.py:71`。

## 3. 候选方案

下表为恢复分析，不是已核实的历史评审记录。

|方案|优点|代价/风险|
|-|-|-|
|A（现行）：管理员服务＋raw响应事件|复用HA授权，保留协议排障|任意命令无白名单、语义锁或快照提交；事件无关联/脱敏保证|
|B：仅语义实体动作|参数和并发更易约束|无法发任意调试命令，不具当前原始排障能力|

## 4. 决策结果

当前结构为A。raw只捕获api.request内Exception并转换error字典，随后发送epson_ef_response(entity_id,id,response)。没有request_id、持久投递或脱敏调用；目标解析在try前，取消也不受此Exception分支的事件保证。证据：`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/services.py:75`。

### 4.1 实施要点

- 公开schema的entity_id为str；闭包list防御不是列表输入承诺；`custom_components/epson_ef/services.py:53`、`custom_components/epson_ef/services.py:88`。
- send_key未知名称/非数字报错，raw结果不等同诊断脱敏包；`custom_components/epson_ef/services.py:56`、`custom_components/epson_ef/diagnostics.py:15`。
- 仅send_key存在即早退，未自修半注册状态；多项服务保留有ST定义；`custom_components/epson_ef/services.py:48`、`tests/system/test_lifecycle.py:188`。

## 备注

真实HA权限/无user_id事件路径定义于 `tests/system/test_lifecycle.py:81`，具体执行结果另查测试记录。协议命令风险与诊断隐私边界见[模块风险](../risk.md)。
