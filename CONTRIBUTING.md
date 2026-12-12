# 贡献指南

本文是 Epson EF Projector 的开发者手册，适用于代码、测试、设备验证、翻译和文档贡献。贡献流程参考 [Home Assistant](https://github.com/home-assistant/core/blob/dev/CONTRIBUTING.md) 和 [aiohttp](https://github.com/aio-libs/aiohttp/blob/master/CONTRIBUTING.rst)，规格先行、可测试与可追溯原则参考 [GitHub Spec Kit 的 SDD 说明](https://github.com/github/spec-kit/blob/main/spec-driven.md#core-principles)；具体要求以本仓库为准。

根目录使用 `CONTRIBUTING.md`，便于 GitHub 在 Issue 和 Pull Request 入口展示贡献说明，见 [GitHub 贡献指南约定](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors)。

## 1. 如何参与

- **报告问题**：先搜索已有 [Issues](https://github.com/aixmoyu/ha-epson-ef-projector/issues)。提供集成版本、HA 版本、设备型号与固件、复现步骤、预期和实际行为，以及脱敏日志。说明发生时的电源状态和其他控制端操作。
- **建议功能**：描述使用场景、设备证据和预期行为。涉及公共接口或架构的方案，在 Issue 或 Draft PR 中先说明设计和影响范围，便于评审。
- **提交修复、测试或文档**：从自己的 Fork 创建分支，提交目标为本仓库 `main` 的 PR。小型且边界明确的修复可直接提交 PR；一个 PR 解决一个明确问题。
- **补充设备证据**：记录型号、固件、命令与参数、响应、读回值、观察到的效果和验证日期。区分 App 调用证据、真机观测与模拟场景。

讨论请围绕可复现事实和具体改动。公开附件中移除用户地址、序列号、身份标识及个人凭据；不要提交设备 APK、无权分享的资料或本地调试产物。贡献遵循本仓库的 [Apache-2.0 许可证](LICENSE)，引用第三方代码或资料时注明来源。

## 2. 开始前必须阅读架构

**开始设计或修改代码前，必须先阅读 [docs/architecture/README.md](docs/architecture/README.md)。** 先确认代码基线和验证状态，再阅读 [逻辑视图](docs/architecture/architecture_views/logical_view.md)、[进程视图](docs/architecture/architecture_views/process_view.md)，以及目标模块的边界、设计、功能树、原则、ADR 和风险。

|改动归属|模块入口|
|-|-|
|配置、身份、服务、诊断、加载和卸载|[entry-core](docs/architecture/subsystems/entry-core/boundaries.md)|
|HTTP、Digest、固件语义、对焦闭环|[pjctl-transport](docs/architecture/subsystems/pjctl-transport/boundaries.md)|
|共享快照、轮询、后台诊断、具名声明|[state-coordinator](docs/architecture/subsystems/state-coordinator/boundaries.md)|
|实体装配、状态投影、用户动作和恢复|[entity-platforms](docs/architecture/subsystems/entity-platforms/boundaries.md)|
|UT、ST、独立设备模型、工具和 CI|[verification-harness](docs/architecture/subsystems/verification-harness/boundaries.md)|

架构文档是由代码派生的知识库。遇到 `needs-regeneration`、旧行号或正文与代码冲突时，回到实际代码核对；`generated-unreviewed` 不表示经过独立评审。固件语义以 [const.py](custom_components/epson_ef/const.py) 的实测注释和 [api.py](custom_components/epson_ef/api.py) 的 docstring 为准，不凭命令名称猜测效果。

动手前，在 Issue 或 PR 中用几句话写清：本次改变什么行为、由哪个模块负责、哪些消费者受影响、如何验证。普通局部修改无需另写设计文档。

## 3. 设计与修改范围

- **保持架构一致**：遵循既有模块边界、依赖方向、状态所有权和生命周期。
- **遵循手术刀原则**：小特性只修改必要的实现、测试与文档，不夹带无关重构。
- **慎改公共层**：公共接口或架构变更需明确影响、比较方案并记录关键决策。
- **规格先行**：实现前写清需求、范围、非目标和验收条件。
- **区分需求与设计**：规格说明做什么和为什么，设计说明如何实现。
- **验收可测试**：每项需求对应可观察结果，并覆盖必要的异常与边界。
- **显式澄清**：重要歧义标为待确认，不用猜测补成事实。
- **保持简单**：复用现有能力，避免为假想需求增加抽象或依赖。
- **保持可追溯**：需求、设计、测试和功能树相互对应。
- **文档同改**：行为、接口或边界变化与相关架构文档在同一变更交付。

## 4. 搭建开发环境

以下命令在仓库根目录执行，面向 Linux/macOS。解释器与依赖约束以 [CI](.github/workflows/tests.yml) 和相应依赖文件为准。

测试布局参考 [Ansible 的分层测试与支持目录](https://github.com/ansible/ansible/tree/devel/test) 和 [Home Assistant 的 fixtures 组织](https://github.com/home-assistant/core/tree/dev/tests)：

```text
tests/
├── unit/       # 离线 UT 与组件测试
├── system/     # 真实 HA ST；专属 conftest、helpers 与 pytest.ini
├── support/    # UT/ST 共用的独立设备模型代码
└── fixtures/   # 冻结协议、只读响应和唤醒时序样本
```

共享支持代码不依赖 HA；HA 专属 fixture 与运行时选择留在 `tests/system/`，不放入根级 conftest。根 `pytest.ini` 默认收集 unit 并忽略 system，ST 通过自己的 `-c` 配置运行。

### 离线开发

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt

ruff check custom_components tests tools --select F,E9
python -m unittest discover -s tests/unit -t . -v
python tools/check_mutations.py
git diff --check
```

开发时可先运行目标文件，例如 `python -m pytest tests/unit/test_entity_behaviors.py -q`；本地完整离线测试也可使用 `python -m pytest tests/unit/ -q`。提交前对齐上述 CI 入口，不直接运行单个测试文件来代替完整收集。

### 真实 HA 系统测试

使用独立虚拟环境。当前矩阵分别为最低 HA 2024.12.0 和测试基线 HA 2026.12.2，具体约束见 [最低版本依赖](requirements-st-min.txt) 与 [当前基线依赖](requirements-st-current.txt)。当前基线需要 Python 3.14.2 或更高的匹配版本。

```bash
python3.12 -m venv env/ha-min
env/ha-min/bin/python -m pip install -r requirements-dev.txt -r requirements-st-min.txt
env/ha-min/bin/python -m pytest -p homeassistant -c tests/system/pytest.ini tests/system/ -q

python3.14 -m venv env/ha-current
env/ha-current/bin/python -m pip install -r requirements-dev.txt -r requirements-st-current.txt
env/ha-current/bin/python -m pytest -p pytest_homeassistant -c tests/system/pytest.ini tests/system/ -q
```

`-p` 显式先加载匹配的 HA 测试插件，避免 `respx` 等插件提前导入 `httpx`，使当前 HA 的 HTTP 别名初始化失败。

**UT 和 ST 必须在不同进程运行。** 不把 `tests/unit/` 与 `tests/system/` 合成一次 pytest 收集，以免离线 HA 替身污染真实运行时。

覆盖率流程以当前基线环境为例，最低版本矩阵同样执行；CI 配置仍是实际门禁来源：

```bash
env/ha-current/bin/python -m coverage run --data-file=coverage-ut -m unittest discover -s tests/unit -t . -v
env/ha-current/bin/python -m coverage run --data-file=coverage-st -m pytest -p pytest_homeassistant -c tests/system/pytest.ini tests/system/ -q
env/ha-current/bin/python -m coverage combine --keep coverage-ut coverage-st
env/ha-current/bin/python -m coverage json --fail-under=0 -o coverage.json
env/ha-current/bin/python -m coverage report
```

[覆盖率配置](.coveragerc) 启用分支采集，95% 门禁约束合并报告的总指标，并非语句与分支各 95%。先保存 JSON，再执行阈值检查，以便失败时保留证据。hassfest 与 HACS 工作流另行检查集成资源和安装契约。

## 5. 怎样补测试和设备证据

围绕可观察行为组织测试：一个普通功能应有清晰的正常路径守护；根据风险增加错误、边缘和边界用例，复合条件要覆盖关键操作数及分支。优先补能复现缺陷的失败用例，再修实现；避免重复断言和只匹配源码文字的空泛测试。

- `tests/unit/` 保持不导入 HA；沿用现有伪包及接口替身加载方式。不要在测试类之间插入 `unittest.main()`。
- HA 配置项、平台、服务权限、注册表和恢复生命周期使用 `tests/system/` 验证；修改共享层时核对全部受影响消费者。
- 协议预期来自冻结 App 调用证据、真机样本和明确的场景模型，见 [独立契约](tests/fixtures/pjctl_contract.json)。**不得直接从生产常量生成期望值，或让 mock 无条件接受生产实现。** 修改模型时说明来源、假设和适用范围。
- 时序、速度、断连、丢 ACK 等注入场景与实测事实分别记录。真实 HA 加模拟设备的 ST 不能替代真实硬件验收；定向变异检出也不是全项目变异覆盖率。
- 测试必须验证状态、请求、异常或资源回收等结果。不能通过放宽 mock、移除断言、排除生产代码或降低覆盖率门禁来掩盖失败。

设备验证只在自己管理或已获授权的设备上执行，先读 [工具说明](tools/README.md)。`diagnose_state.py` 默认只读，显式 `--toggle-power` 才发送电源键；`verify_full.py` 会执行 HOME、设置同值回写和电源回环，并尽力恢复初始电源。恢复可能失败，原页面不会自动恢复。报告中写明实际执行内容、结果和未验证项。

## 6. 修改代码时同步架构文档

**代码与受影响的架构文档必须作为同一变更交付。** 每次代码修改都要核对相关功能树、设计和源码映射；不能只在 PR 中写“之后补文档”，或只换 `base_commit` 就声称完成同步。

|实际变化|必须核对并更新的内容|
|-|-|
|单个功能行为、错误或边界|模块 `function_tree.yml` 的功能点/规格/约束、`module_design.md`；涉及风险或跨模块场景时同步对应条目|
|新增/删除实体、设置或动作|声明、翻译、身份/遗留清理和测试；模块/全局功能树、装配清单及相关设计|
|公共接口、状态所有权、依赖、锁或生命周期|受影响模块的 `boundaries.md`、设计、原则和风险；相关全局视图/场景；形成设计决策时更新或新增 ADR|
|协议新发现、实测更正|先更新 `const.py` 注释或 `api.py` docstring，再同步协议设计、功能约束和独立测试证据；保留被推翻的结论|
|测试、模型、工具、依赖或 CI|`verification-harness` 功能树与设计、相关风险、开发/部署视图中的验证路径和环境矩阵|
|仅拼写、排版或链接|对应文档及链接；没有行为、边界和映射变化时无需新增功能节点，在 PR 中说明核对结论|

实现细节变化也要检查旧源码行号是否漂移；若能力与约束未变，保留原功能 ID，仅修正受影响映射。范围确实未涉及某类产物时，说明依据，不制造无意义的文档差异。

### 架构文档更新步骤

以下规则已摘录为公开维护流程，可直接按现有产物结构更新，无需本地 skill 或专用脚本。

1. **定位范围**：从架构索引和功能树找到目标模块，仅更新受影响产物，跨模块变更核对全部消费者。
2. **回到代码**：核对职责、依赖、接口、状态、并发和异常路径，每条实现结论附真实的仓库相对路径与行号。
3. **同步产物**：更新相关视图、模块设计、功能树、原则、风险和 ADR，区分计划、已实现行为与未验证项。
4. **合并挂钩**：按业务语义合并跨模块能力，保留稳定 ID，同步全局与模块的功能映射和依赖。
5. **核对结果**：检查结构、源码锚点、相对链接、接口签名和计数，独立复核未执行时如实保留未评审状态。

### 产物与功能树规则

- **固定结构**：全局保留逻辑、开发、进程、部署、场景五视图及风险、原则、ADR 和功能树；模块保留功能树、边界、设计、风险、原则、ADR 六类。
- **节点类型**：功能树顶层为节点列表，类型仅用 `directory`、`function`、`function_point`、`function_spec`、`function_constraint`。
- **节点层级**：`directory` 只含目录或功能且不能为空；`function` 只细分功能点、规格或约束，后三者均为叶节点。
- **业务命名**：每个节点有唯一 ID，功能用业务能力命名，不以类名或方法名充当功能名。
- **代码映射**：每个功能的 `node_context.code_mapping` 指向真实代码，优先文件夹并补必要入口行号。
- **双向追溯**：全局维护 `module_refs`、`module_functions` 和 `depends_on`，模块维护对应的 `global_function_refs`，引用必须有效且彼此一致。
- **证据边界**：缺少证据时标明具体待确认问题，不将文档、模拟结果或作者自检当作真实实现和现场验收。
- **决策与风险**：架构决策比较至少两种可行方案并记录依据，历史 ADR 保留替代关系，已修复问题与残余风险分别说明。
- **索引与链接**：新增架构产物登记到索引，链接使用相对路径，不另建平行知识库或把过程报告放入集成目录。

### 基线与验证状态

单快照发布以版本标签 `source_ref` 和 `source_fingerprint` 锚定源码，避免根提交自引用自身 hash；连续开发时可用 `base_commit` 锚定代码提交，未提交源码标明 `source_state: working-tree`。只修改文档无需移动源码基线。正文尚未同步时保留 `verification_status: needs-regeneration`，不能只换 hash 就声称完成更新，也不能把未执行的检查或独立评审写成通过。

## 7. 提交与 Pull Request

提交信息使用 `<type>: <一句话>`，`type` 为 `feat`、`fix`、`docs`、`test` 或 `chore`。一次提交只做一件事；相关代码、测试和架构同步可以在同一提交中完成。涉及固件实测时，在正文注明验证方式、设备/固件与日期。

PR 应包含：

- **问题与结果**：触发条件、原行为、修改后的行为，必要时关联 Issue。
- **范围与设计**：所属模块、是否改公共契约或架构、受影响消费者；共享/架构修改提供方案依据和必要 ADR。
- **验证证据**：实际执行的命令和结果；未运行、仅模拟或尚待真机验证的部分单独写清。
- **文档同步**：列出更新的功能树、设计、风险或视图；无相关变化时说明核对结论。
- **兼容与副作用**：涉及身份、实体键、迁移、设备写入或恢复时说明影响和失败处理。

尚待反馈、验证或设计决策的贡献使用 Draft PR；准备完成后再请求正式评审。回应评审时保持改动范围可追踪，合并前确保适用的 CI 检查通过。

不要提交 `logs/`、虚拟环境、覆盖率数据、缓存或设备抓取产物。版本号唯一载体是 [manifest.json](custom_components/epson_ef/manifest.json) 的 `version`，仅在明确涉及发版时调整。

## 8. 提交前检查

- [ ] 已读架构索引、相关视图和目标模块产物，核对了文档基线与实际代码。
- [ ] 小特性符合手术刀原则；公共/架构变更有清楚的影响分析和可审阅决策。
- [ ] 行为、边界、异常、取消和共享消费者按需测试；mock 有独立依据。
- [ ] 已执行适用的 lint、UT、ST、变异和覆盖率检查，未执行部分如实说明。
- [ ] 相关功能树、源码映射、边界、设计、风险、ADR、翻译和用户说明已同步核对。
- [ ] 架构元数据和验证状态真实，功能树结构、引用和链接已核对。
- [ ] `git diff --check` 通过，差异中没有无关重构、本地产物或用户隐私。
