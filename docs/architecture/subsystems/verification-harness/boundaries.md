---
project: ha-epson-ef-projector
type: boundaries
description: "本模块拥有离线回归、独立设备协议模型、真实 HA 系统测试、定向变异及覆盖率门禁，并提供人工设备工具。它消费生产实现验证行为，真实 HA 加模拟设备的结果仍不等于真实硬件验收。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块边界：verification-harness

## 模块范围

|维度|本模块负责|模块外责任|证据|
|-|-|-|-|
|离线回归|协议、不可变声明、35 实体、并发/取消、身份 helper 和导出行为|运行时协议、共享快照与 HA 装配实现|`tests/unit/test_api.py:121`、`tests/unit/test_const_contract.py:36`、`tests/unit/test_state_and_entities.py:349`、`tests/unit/test_review_fixes.py:306`、`tests/unit/test_diagnostics.py:12`|
|独立判据和 HTTP|冻结 App/设备契约、样本回放、状态模型、本机真实 aiohttp 服务|设备固件实现、认证物理仿真和全部硬件状态|`tests/support/projector.py:1`、`tests/support/projector.py:288`、`tests/fixtures/pjctl_contract.json:24`、`tests/unit/test_protocol_reference.py:22`|
|真实 HA ST|实际配置流、注册表/存储、实体/服务、生命周期与失败清理|真实设备上的画面、运动停止、网络环境和深待机|`tests/system/conftest.py:41`、`tests/system/conftest.py:65`、`tests/system/test_lifecycle.py:31`、`tests/system/test_identity.py:14`|
|质量入口|6 项开发依赖、匹配 HA 依赖、完整 lint、9 项变异、UT/ST 合并覆盖率和证据上传|软件发布与现场接受标准|`requirements-dev.txt:1`、`.github/workflows/tests.yml:16`、`.github/workflows/tests.yml:25`、`tools/check_mutations.py:19`|
|人工设备工具|默认只读诊断、显式盲电源键、带恢复尝试的硬件 smoke|HA 实体路由与无条件恢复初始设备状态的保证|`tools/diagnose_state.py:43`、`tools/verify_full.py:55`、`tools/verify_full.py:108`|

## 上下游总览

```text
开发者 / push / PR → tests workflow
  ├→ lint + 离线 unittest + 定向变异
  └→ 双 HA 矩阵：UT 独立进程 + ST 独立进程 → 合并覆盖率 / JSON / 数据上传
离线测试 → 生产逻辑 + HA 接口替身 + 本机独立协议/设备模型
真实 HA ST → 完整集成 → 真实 HTTP → 同一独立设备模型
人工操作者 → 设备工具 → 生产 API → 指定真机
push / PR / 每日定时 / 手动 → HACS / hassfest 资源 action
```

图证据：`.github/workflows/tests.yml:3`、`.github/workflows/tests.yml:18`、`.github/workflows/tests.yml:48`、`tests/unit/test_entity_behaviors.py:21`、`tests/system/conftest.py:65`、`tools/verify_full.py:21`、`.github/workflows/hacs.yml:3`。

## 上游依赖（Inbound / 谁依赖我）

|调用方|交互|契约与证据|
|-|-|-|
|开发者 / test job|unittest 发现、ruff、变异 CLI|`python -m unittest discover -s tests/unit -t . -v`；lint 覆盖生产、UT、ST、tests/support 和 tools；`.github/workflows/tests.yml:18`|
|system job|两组匹配解释器/HA，分进程 UT/ST|Python3.12/HA2024.12.0 与 Python3.14/HA2026.12.2；`.github/workflows/tests.yml:31`、`.github/workflows/tests.yml:48`|
|人工操作者|Python CLI|显式 host 或 EPSON_HOST、可选端口；JSON 和非零失败退出；`tools/diagnose_state.py:64`、`tools/verify_full.py:124`|
|GitHub 事件|资源工作流|HACS/hassfest 均含 push/PR/每日定时/手动；`.github/workflows/hacs.yml:3`、`.github/workflows/hassfest.yml:3`|

## 下游依赖（Outbound / 我依赖谁）

|被依赖方|目的与交互|强弱及边界|证据|
|-|-|-|-|
|生产集成目录|加载真实 API、协调器、平台或 helper|测试强依赖；替身路径不完整复现 HA|`tests/unit/test_api.py:29`、`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_review_fixes.py:344`|
|tests/support 契约与模型|独立 golden、状态推进、故障注入、本机 HTTP|参考测试/ST 强依赖；模型不导入集成|`tests/support/projector.py:1`、`tests/support/projector.py:21`、`tests/support/projector.py:318`|
|HA 与测试夹具|真实框架配置/服务/注册表/存储|ST 强依赖，UT 不安装 HA；进程必须隔离|`tests/system/conftest.py:1`、`requirements-st-min.txt:2`、`requirements-st-current.txt:2`|
|开发依赖|aiohttp、voluptuous、pytest、ruff、pyflakes、coverage|未完整锁版本；pyflakes 缺失可 skip|`requirements-dev.txt:1`、`tests/unit/test_static.py:13`|
|真机 pjctl|设备工具真实读写|仅人工命令路径依赖，CI 不启动工具访问真机|`tools/diagnose_state.py:40`、`tools/verify_full.py:124`、`.github/workflows/tests.yml:20`|
|外部 action / artifact 服务|资源检查、证据上传|外部行为不由本仓库实现，未定义发布步骤|`.github/workflows/hacs.yml:16`、`.github/workflows/hassfest.yml:15`、`.github/workflows/tests.yml:60`|

## 防腐层与协议转换

伪包绕开生产装配根；AST 加载器移除 HA 与部分本地基类导入并注入替身，身份测试仅抽取四个 helper。ST 使用独立进程加载真实 HA 和完整集成，避免 sys.modules 替身污染。证据：`tests/unit/test_api.py:22`、`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_review_fixes.py:344`、`tests/system/conftest.py:3`、`.github/workflows/tests.yml:48`。

参考服务器独立读取冻结 JSON，检查 HTTP/Digest/token，并由场景模型推进设备状态；这是测试适配边界，不是生产协议层的另一份运行依赖。契约的数值域、来源和模拟局限必须按 provenance 区分。证据：`tests/support/projector.py:21`、`tests/support/projector.py:114`、`tests/support/projector.py:300`、`tests/fixtures/pjctl_contract.json:24`。

枚举 JSON 是静态参考，生产代码及 Python 设备工具没有加载调用；不能据名字推断曝光或可用能力。资料见 `tools/enum_map.json:2`、`tools/enum_map.json:104`，实际加载路径见 `tools/verify_full.py:21`。

## 边界变更记录

|日期|变更|依据|关联产物|
|-|-|-|-|
|2026-12-12|从旧离线范围重建，纳入独立协议模型、真实 HA ST、定向变异与覆盖率证据；更正设备工具副作用和失败契约|`tests/unit/test_protocol_reference.py:56`、`tests/system/conftest.py:1`、`.github/workflows/tests.yml:22`、`tools/diagnose_state.py:43`|[设计](module_design.md)、[功能树](function_tree.yml)、[风险](risk.md)|

## 全局功能树合并映射

现有 function ID 和全局挂钩保留；新增职责细化为 function_point，由全局合并阶段同步详细能力，不新增平行模块或发行单元。

|本模块 function|全局 function|当前能力|
|-|-|-|
|VH-101|G-VH-101|协议交互，包含独立 golden、样本、真实 HTTP/状态模型|
|VH-102|G-VH-102|声明、翻译、35 实体装配与动作|
|VH-103|G-VH-103|故障/身份及真实 HA 生命周期验证|
|VH-104|G-VH-104|lint、双 HA、9 项变异、覆盖率和证据门禁|
|VH-105|G-VH-105|默认只读诊断及显式电源键|
|VH-106|G-VH-106|设备 smoke、确认、恢复尝试和机器结果|
|VH-107|G-VH-107|静态枚举参考|

本轮按代码重生成，未运行测试或真机工具，未增加独立评审通过声明。

目录边界：`tests/unit/`与`tests/system/`分别执行；`tests/support/`共享模型代码不依赖HA，`tests/fixtures/`仅保存静态协议与设备样本。默认收集由`pytest.ini:3`隔离，HA专属fixture与版本选择留在`tests/system/conftest.py:16`、`tests/system/helpers.py:5`。
