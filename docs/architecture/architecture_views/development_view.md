---
project: "ha-epson-ef-projector"
type: view
description: "从已提交源码重建工程结构、依赖工具链与开发验证路径。区分 HA 接口替身、独立协议模型上的真实 HTTP、双版本真实 HA 系统测试与真机工具，并明确覆盖率和变异门禁的实际范围。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 开发视图（源码结构与开发者视角）

本页按 A1 开发维度从代码与配置重新生成，沿用五个模块 ID。具体测试、真机和远端CI结果及独立评审状态需分别核对；以下内容是仓库定义和静态结构，不是执行通过记录。验证入口见 `.github/workflows/tests.yml:16`、`tests/system/conftest.py:1`、`tools/verify_full.py:2`。

## 1. 源码仓库工程结构

```text
仓库根
├── custom_components/epson_ef/ → HA 直接加载的集成源码与资源
│   ├── __init__.py / config_flow.py / services.py / diagnostics.py
│   ├── api.py                 → 无 HA 导入的 pjctl 客户端
│   ├── coordinator.py / const.py
│   ├── entity.py / 七个平台 .py
│   └── manifest.json / strings.json / translations/ / services.yaml / brand/
├── tests/
│   ├── unit/                  → 11 个离线 UT/组件测试文件
│   ├── system/                → 3 个真实 HA ST 文件、专属夹具和配置
│   ├── support/               → 独立 HTTP/设备模型代码
│   └── fixtures/              → 冻结协议与 HB71 JSON 样本
├── pytest.ini                 → 默认离线收集；ST 用专属 -c 配置
├── tools/                     → 设备诊断、硬件 smoke、定向变异门禁
├── requirements-dev.txt       → 6 项未锁版本的开发依赖
├── requirements-st-*.txt      → 最低/当前 HA 的匹配测试依赖
├── .coveragerc / hacs.json    → 覆盖率门禁与安装契约
└── .github/workflows/         → tests、HACS、hassfest
```

结构证据：装配根转发七平台，manifest 声明配置流与本地轮询；离线加载器替换 HA 依赖，ST 夹具调用真实 HA，协议模型读取自身契约 JSON。见 `custom_components/epson_ef/__init__.py:25`、`custom_components/epson_ef/manifest.json:10`、`tests/unit/test_state_and_entities.py:112`、`tests/system/conftest.py:65`、`tests/support/projector.py:21`。测试数量为本轮对两个测试目录的 AST 静态统计，详见 §3。

|开发单元|源码范围|交付或执行目标|代码依据|
|-|-|-|-|
|entry-core|装配、配置流、服务、诊断|HA 配置项、稳定身份与支持入口|`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/config_flow.py:25`|
|pjctl-transport|集成目录的 `api.py`|HA、测试、设备工具共用客户端|`custom_components/epson_ef/api.py:92`、`tools/verify_full.py:21`|
|state-coordinator|集成目录的 `coordinator.py`、`const.py`|状态快照、后台读取与不可变声明|`custom_components/epson_ef/coordinator.py:26`、`custom_components/epson_ef/const.py:18`|
|entity-platforms|七个平台及 `entity.py`|HA 平台实体|`custom_components/epson_ef/__init__.py:25`、`custom_components/epson_ef/entity.py:13`|
|verification-harness|`tests/`（unit/system/support/fixtures）、`tools/`、依赖与 CI|离线断言、真实 HA＋模拟设备 ST、设备观察和门禁证据|`tests/unit/test_entity_behaviors.py:20`、`tests/system/test_lifecycle.py:31`、`.github/workflows/tests.yml:7`|

五个模块是维护分组，共同交付为一个 HA 集成源码目录，不是五个发行包。装配根直接创建 API/协调器并转发平台；现有三个工作流没有二进制编译、容器构建或发布包步骤。证据：`custom_components/epson_ef/__init__.py:274`、`custom_components/epson_ef/__init__.py:289`、`custom_components/epson_ef/__init__.py:302`、`.github/workflows/tests.yml:7`、`.github/workflows/hacs.yml:10`、`.github/workflows/hassfest.yml:10`。

## 2. 构建与依赖工具链

### 2.1 构建与验证命令

运行物是 manifest 描述的 Python 集成源码。ST 使用与依赖文件匹配的 Python，并与离线测试分进程执行，避免替身导入状态进入真实 HA。证据：`custom_components/epson_ef/manifest.json:10`、`.github/workflows/tests.yml:31`、`.github/workflows/tests.yml:48`、`tests/system/conftest.py:1`。

|动作|命令或入口|作用与限制|
|-|-|-|
|准备离线环境|`python3 -m venv .venv`；激活后 `python -m pip install -r requirements-dev.txt`|6 项开发依赖，不安装 HA；`requirements-dev.txt:1`|
|完整离线回归|`python -m unittest discover -s tests/unit -t . -v`|CI 离线入口，包含本机 HTTP 参考服务器；`.github/workflows/tests.yml:20`、`tests/unit/test_protocol_reference.py:56`|
|本地离线 pytest|`python -m pytest tests/unit/ -q`|收集 unittest 用例，另起进程运行 ST；`requirements-dev.txt:3`、`tests/unit/test_api.py:101`、`tests/system/conftest.py:3`|
|完整 lint|`ruff check custom_components tests tools --select F,E9`|与 CI 目录和规则一致；`.github/workflows/tests.yml:18`|
|定向变异|`python tools/check_mutations.py`|临时副本执行 9 项哨兵；`.github/workflows/tests.yml:22`、`tools/check_mutations.py:19`|
|最低 HA 环境|Python 3.12：`python -m pip install -r requirements-dev.txt -r requirements-st-min.txt`|HA2024.12.0 与匹配社区夹具；`.github/workflows/tests.yml:32`、`requirements-st-min.txt:2`|
|当前 HA 环境|Python 3.14：`python -m pip install -r requirements-dev.txt -r requirements-st-current.txt`|官方 HA 夹具2026.12.2，依赖注释要求 Python≥3.14.2；`.github/workflows/tests.yml:36`、`requirements-st-current.txt:1`|
|真实 HA ST|`python -m pytest -c tests/system/pytest.ini tests/system/ -q`|实际 HA 加载和路由，设备为模拟服务器；`.github/workflows/tests.yml:50`、`tests/system/conftest.py:41`|
|资源校验|HACS、hassfest workflows|外部资源检查，不代替 HA ST 或真机验收；`.github/workflows/hacs.yml:16`、`.github/workflows/hassfest.yml:15`|
|只读设备诊断|`python tools/diagnose_state.py <host> --port 8080`|默认 GET；显式 `--toggle-power` 才追加盲切换26；JSON、失败退出1；`tools/diagnose_state.py:43`、`tools/diagnose_state.py:58`、`tools/diagnose_state.py:64`|
|硬件 smoke|`python tools/verify_full.py <host> --port 8080`|HOME、同值待机模式写入、电源回环；尽力恢复初始电源，JSON/退出码；`tools/verify_full.py:55`、`tools/verify_full.py:124`|

工具主机取位置参数或 `EPSON_HOST`，缺失则退出；两者均支持 `--port`。诊断工具遇 timeout/unavailable 停止后续探查；smoke 探测重试耗尽仍抛错，不能把未知当 off。证据：`tools/diagnose_state.py:54`、`tools/diagnose_state.py:66`、`tools/verify_full.py:31`、`tools/verify_full.py:135`。

### 2.2 依赖与版本管理

|依赖层面|机制与版本|边界|
|-|-|-|
|HA 运行框架|HACS 最低 HA2024.12.0|安装契约与 ST 矩阵分别定义；`hacs.json:3`、`.github/workflows/tests.yml:31`|
|生产依赖|aiohttp；配置流/服务的 voluptuous 和 HA API；manifest `requirements: []`|集成不要求额外 pip 包；API 无 HA 导入；`custom_components/epson_ef/api.py:3`、`custom_components/epson_ef/config_flow.py:7`、`custom_components/epson_ef/manifest.json:15`|
|离线开发|aiohttp、voluptuous、pytest、ruff、pyflakes、coverage|6 项均未锁版本；`requirements-dev.txt:1`|
|最低 ST|pytest-homeassistant-custom-component0.13.190、HA2024.12.0、pycares4.4.0|固定匹配运行时及兼容依赖；`requirements-st-min.txt:1`|
|当前 ST|pytest-homeassistant2026.12.2、pytest-timeout2.4.0|匹配官方夹具，不是完整传递依赖锁；`requirements-st-current.txt:1`|
|CI 平台/action|ubuntu-latest；离线 Python3.13，ST Python3.12/3.14；checkout@v4、setup-python@v5、upload-artifact@v4|解释器未固定补丁版本，action 未固定完整 commit；`.github/workflows/tests.yml:9`、`.github/workflows/tests.yml:31`、`.github/workflows/tests.yml:62`|
|资源 action|hacs/action@main、hassfest@master|分支引用会随上游变化；`.github/workflows/hacs.yml:16`、`.github/workflows/hassfest.yml:15`|
|集成版本|manifest0.1.0|从实际字段读取；`custom_components/epson_ef/manifest.json:16`|

## 3. 测试策略与布局

```text
tests/：伪会话 + HA 接口替身 + 真实本机 HTTP/独立设备模型
       ├→ test job：Python3.13 → 全范围 lint → unittest → 定向变异
       └→ system job：独立进程 UT → coverage-ut
tests/system/：真实 HA + 模拟投影仪 → 独立进程 ST → coverage-st
       └→ 每组 HA：显式合并 → JSON → 95% 总指标门禁 → 上传证据
HACS / hassfest → 独立资源校验
tools/ 设备命令 → 人工真机观察，不由上述测试启动真实硬件
```

拓扑证据：离线加载器编译生产模块并替换依赖，实体行为测试使用真实 HTTP；ST 加载实际 HA 配置项；工作流将 UT/ST 分成两次覆盖率进程。见 `tests/unit/test_state_and_entities.py:112`、`tests/unit/test_entity_behaviors.py:21`、`tests/system/conftest.py:65`、`.github/workflows/tests.yml:48`。

|修改目标|优先测试入口|覆盖目标与边界|
|-|-|-|
|Digest、请求、固件载荷|`tests/unit/test_api.py`、`tests/unit/test_protocol_reference.py`|假会话分支＋真实 aiohttp/Digest、错误、27条慢读计划、HB71样本回放；`tests/unit/test_api.py:121`、`tests/unit/test_protocol_reference.py:22`、`tests/unit/test_protocol_reference.py:65`、`tests/unit/test_protocol_reference.py:134`|
|不可变目录、稳定选项|`tests/unit/test_const_contract.py`、协议参考测试|冻结/关键词构造、翻译、稳定键和独立 wire 契约；`tests/unit/test_const_contract.py:36`、`tests/unit/test_protocol_reference.py:39`|
|快照、实体装配/动作|`tests/unit/test_state_and_entities.py`、`tests/unit/test_entity_behaviors.py`|35标识、发布/失败/恢复；HA接口为替身，设备协议用本机HTTP；`tests/unit/test_state_and_entities.py:349`、`tests/unit/test_entity_behaviors.py:21`、`tests/unit/test_entity_behaviors.py:51`|
|诊断、取消、身份、回归|`tests/unit/test_review_fixes.py`、`tests/unit/test_coordinator_conditions.py`、`tests/unit/test_regressions.py`、`tests/unit/test_diagnostics.py`|受控交错、worker条件、定向清理、管理员注册及导出委托；`tests/unit/test_review_fixes.py:27`、`tests/unit/test_coordinator_conditions.py:58`、`tests/unit/test_regressions.py:249`、`tests/unit/test_diagnostics.py:12`|
|真实 HA 接入/生命周期|`tests/system/test_config_flow.py`、`tests/system/test_identity.py`、`tests/system/test_lifecycle.py`|配置、真实注册表/存储、35实体、权限/事件/脱敏、reload及失败清理；`tests/system/test_config_flow.py:16`、`tests/system/test_identity.py:14`、`tests/system/test_lifecycle.py:31`、`tests/system/test_lifecycle.py:81`、`tests/system/test_lifecycle.py:162`|
|工具输出、未知状态、恢复|`tests/unit/test_verification_tool.py`|不盲切换、模式未知不写、恢复电源、JSON/退出码及默认只读；`tests/unit/test_verification_tool.py:18`、`tests/unit/test_verification_tool.py:53`、`tests/unit/test_verification_tool.py:67`、`tests/unit/test_verification_tool.py:112`|
|未定义名字、重定义|`tests/unit/test_static.py`|pyflakes子进程；依赖缺失skip；CI另运行F/E9；`tests/unit/test_static.py:13`、`.github/workflows/tests.yml:19`|

静态规模：`tests/unit/` 11文件、209个 `test_` 方法定义；`tests/system/` 3文件、23个 `test_` 函数定义。subTest 不另算方法，这不是覆盖率、运行收集数或通过记录。统计范围是两个目录的 `test_*.py`；定义示例见 `tests/unit/test_api.py:102`、`tests/unit/test_entity_behaviors.py:61`、`tests/system/test_lifecycle.py:31`。

独立设备模型不导入集成，读取冻结契约；契约记录 App 调用点、设备样本和注入时序的来源及局限。只读 HB71 样本与唤醒样本约束相关场景，不能推出完整固件或物理模型正确。证据：`tests/support/projector.py:1`、`tests/support/projector.py:21`、`tests/fixtures/pjctl_contract.json:24`、`tests/fixtures/pjctl_contract.json:36`。ST 使用真实 HA 与 HTTP，但另一端仍是模拟投影仪；画面、机械停止、网络环境与深待机仍需现场观察。见 `tests/system/conftest.py:41`、`tools/verify_full.py:4`、`tools/verify_full.py:99`。

覆盖率：`.coveragerc:2` 启用分支采集，`:3` 限定生产集成，`:9` 将报告总指标阈值设为95%。这是语句与分支机会合并后的总覆盖度，**不是单独分支覆盖率≥95%**。每组 ST 矩阵分别执行 `coverage run --data-file=coverage-ut -m unittest discover -s tests/unit -t . -v` 和 `coverage run --data-file=coverage-st -m pytest -c tests/system/pytest.ini tests/system/ -q`，再显式 `coverage combine --keep coverage-ut coverage-st`。先用 `coverage json --fail-under=0 -o coverage.json` 保存证据，再 `coverage report` 执行阈值。上传步骤为 `if: always()`，收集 JSON、原始 UT/ST 和合并数据；上游失败前尚未产出的文件没有可上传证据。见 `.github/workflows/tests.yml:48`、`.github/workflows/tests.yml:56`、`.github/workflows/tests.yml:60`。

定向变异：9项哨兵覆盖 Digest、路径、命令名、电源动作、token数、对焦容差及三个诊断条件。在临时副本逐项改写，运行指定测试并恢复；只有进程返回1且输出含 `FAIL:` 与 `Ran ` 才记检出，导入错误、挂起或基础设施故障不能冒充检出。每项默认60秒超时，最终未全部检出则退出1；这是定向回归哨兵，不是全面变异覆盖分数。证据：`tools/check_mutations.py:19`、`tools/check_mutations.py:77`、`tools/check_mutations.py:91`、`tools/check_mutations.py:118`、`tools/check_mutations.py:143`。

时间边界：test/system job 各限20分钟，ST单例配置60秒超时；配置上限不等于实际耗时。证据：`.github/workflows/tests.yml:10`、`.github/workflows/tests.yml:27`、`tests/system/pytest.ini:4`。

## 4. 开发者入手路径

|步骤|动作|代码与验证落点|
|-|-|-|
|1. 找装配|从setup/unload追踪API、身份、协调器、七平台和服务|`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/__init__.py:329`；模块导航见[逻辑视图](logical_view.md)|
|2. 找实现|固件编码进API，快照发布进协调器，公共身份进实体基类|`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/entity.py:13`|
|3. 改契约|先读固件实测注释；按字段消费不可变定义；核对翻译和独立契约|`custom_components/epson_ef/const.py:18`、`custom_components/epson_ef/const.py:74`、`tests/unit/test_const_contract.py:59`、`tests/unit/test_protocol_reference.py:39`|
|4. 保持状态所有权|写成功才提交；恢复仅补缺失值；不原地改共享快照|`custom_components/epson_ef/coordinator.py:26`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/coordinator.py:118`|
|5. 分层验证|先定位相关测试，再对齐完整lint、离线、变异及两组ST；UT/ST分进程|`.github/workflows/tests.yml:18`、`.github/workflows/tests.yml:48`、`tests/system/conftest.py:3`|
|6. 检查交付|核对差异、manifest和HACS；资源action与运行验收分别报告|`custom_components/epson_ef/manifest.json:16`、`hacs.json:3`、`.github/workflows/hacs.yml:16`|

提交格式、架构约束和知识库同步要求见随仓库维护的[贡献指南](../../../CONTRIBUTING.md)，其中已摘录架构文档更新步骤和功能树规则，贡献者无需本地技能或专用脚本。当前工作流只定义验证和覆盖率证据上传，见 `.github/workflows/tests.yml:16`、`.github/workflows/tests.yml:60`、`.github/workflows/hacs.yml:10`、`.github/workflows/hassfest.yml:10`。

<!-- 2026-12-12 维护入口更正：贡献手册直接提供公开维护规则，移除对本地技能及私有脚本的要求；保留原代码基线。 -->

## 5. 开发环境与产物一致性

|环境|执行对象与产物|一致性保障与限制|
|-|-|-|
|本地离线|生产源码＋HA替身、本机HTTP；测试结果|共用开发依赖和生产实现，依赖与Python补丁未完全锁定；`requirements-dev.txt:1`、`tests/unit/test_entity_behaviors.py:15`|
|CI test job|ubuntu-latest/Python3.13；lint、离线、9项变异结果|lint覆盖生产、UT、ST、模型与工具；变异只改临时副本；`.github/workflows/tests.yml:9`、`.github/workflows/tests.yml:19`、`tools/check_mutations.py:82`|
|CI system job|Python3.12/HA2024.12.0及Python3.14/HA2026.12.2；JSON、原始及合并覆盖率数据|每组使用真实HA＋模拟设备，合并该组UT/ST，以总指标门禁；`.github/workflows/tests.yml:31`、`.github/workflows/tests.yml:48`、`.coveragerc:1`|
|资源CI|HACS/hassfest外部action|push/PR、每日定时、手动触发；不运行真实硬件；`.github/workflows/hacs.yml:3`、`.github/workflows/hassfest.yml:3`|
|用户HA宿主|HA直接加载集成目录|manifest/HACS定义安装契约；ST矩阵只覆盖所定义环境及模拟场景；`custom_components/epson_ef/manifest.json:10`、`hacs.json:3`、`tests/system/conftest.py:41`|
|人工真机|工具经生产API访问显式主机/端口；JSON与退出码|诊断默认只读；smoke有写入，尽力恢复初始电源，恢复失败会报告，不恢复HOME前页面；`tools/diagnose_state.py:43`、`tools/verify_full.py:77`、`tools/verify_full.py:108`|

Gap Backfill：五个模板章节均回到源码/配置补齐；开发单元、测试拓扑、依赖、门禁指标、工具副作用和证据产物有当前锚点。正文未将根README作为事实来源，未保留相互冲突的旧历史追加声明。

剩余边界：开发依赖、action分支和Python次版本仍可漂移，ST不含真实硬件，模型时间/运动部分是有限场景。证据：`requirements-dev.txt:1`、`.github/workflows/tests.yml:15`、`.github/workflows/hacs.yml:16`、`tests/fixtures/pjctl_contract.json:25`。本页不补写执行结果；[待确认: 本基线在目标设备与用户HA环境中的现场表现]，硬件观察入口与模型限制见 `tools/verify_full.py:4`、`tests/fixtures/pjctl_contract.json:25`。

默认 `pytest` 和 `pytest tests/` 仅收集离线层；根配置忽略 system，ST 显式使用独立配置。HA运行时选择位于system/helpers，根级不放HA fixture。证据：`pytest.ini:3`、`tests/system/pytest.ini:1`、`tests/system/helpers.py:5`。
