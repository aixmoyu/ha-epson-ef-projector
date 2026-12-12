---
project: ha-epson-ef-projector
type: index
description: "当前代码基线的架构阅读入口、五子系统边界与生成状态。区分源码事实、作者自检、真实 HA 系统测试入口和仍需物理设备验证的边界。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 架构知识库索引

本库以 `source_ref: v0.1.0` 与源码指纹为基线，核对测试目录、导入与验证入口，保留 **79 个产物路径**：19 个全局产物、五个子系统的59个产物及本索引。测试已统一到 `tests/{unit,system,support,fixtures}/`，相应设计、功能树和代码锚点已同步；不再以更新 hash 代替正文同步。代码仍是事实来源，固件语义优先看相应常量注释和 API docstring。证据入口：`custom_components/epson_ef/`、`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/api.py:173`。

## 基线与验证状态

- `source_ref: v0.1.0` 指向本次单快照发布，`source_fingerprint` 校验实际源码内容；`source_state: committed` 表示源码随快照提交。单一根提交不在自身文件中自引用 commit hash。
- `source_fingerprint` 是59个生产源码/声明、测试、模型、工具、依赖与CI文件的内容快照指纹。输入范围为 `custom_components/epson_ef/`、`tests/`、`tools/`、`.github/workflows/` 中的源码/配置/数据，以及三个依赖清单、`hacs.json`、`.coveragerc`、根 `pytest.ini` 和包标记 `custom_components/__init__.py`。
- 全部79份产物标记为 `generated-unreviewed`。A2/A4 独立评审沿用此前用户跳过的选择；本次生成作者自检不等同于独立评审。
- 测试数、接口和CI矩阵为代码/配置事实，不是本轮或远端执行通过的声明。UT/ST执行结果以验证记录为准，模型测试不能替代真机验收。定义与边界见 `tests/unit/`、`tests/system/conftest.py:1`、`.github/workflows/tests.yml:25`、`tests/fixtures/pjctl_contract.json:25`。

## 当前代码事实

|事实|当前实现|证据|
|-|-|-|
|生产规模|15个Python文件、3352行（含注释和空行）；集成版本0.1.0|`custom_components/epson_ef/`、`custom_components/epson_ef/manifest.json:16`|
|实体|七平台共35个：媒体1、传感器2、连通性1、开关10、选择器4、数值7、按钮10|`custom_components/epson_ef/__init__.py:25`、`tests/system/test_lifecycle.py:31`|
|依赖/安装契约|manifest额外requirements为空；HACS最低HA2024.12.0；API不导入HA|`custom_components/epson_ef/manifest.json:15`、`hacs.json:3`、`custom_components/epson_ef/api.py:3`|
|身份|序列号优先；无序列号固定最初前缀；注册表迁移完成后保存新身份，部分更新不回滚|`custom_components/epson_ef/__init__.py:81`、`custom_components/epson_ef/__init__.py:129`|
|状态发布|复制快照、字段修订和统一通知；恢复可读设置仅补缺失值，成功写入不改变轮询健康|`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/coordinator.py:118`|
|读取计划|快探测通常两条逻辑命令，认证/复查可增加HTTP往返；唤醒去重计划27条、待机1条|`custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:473`|
|慢读|批预算8s、每POST尝试2s、间隔0.2s；超时/不可达停批，成功前台产品探活恢复准入|`custom_components/epson_ef/const.py:377`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:503`、`custom_components/epson_ef/coordinator.py:210`|
|操作锁|电源、静音、对焦、RGB四把操作级锁；raw服务旁路，固件cmdlock仍可能阻塞快请求|`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/api.py:110`、`custom_components/epson_ef/coordinator.py:51`、`custom_components/epson_ef/services.py:64`|
|电源确认|HA传45s，只覆盖确认阶段；初始探测、按键、后续刷新在外；未确认刷新后报错|`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:159`|
|对焦|容差内返回、不可读返回None、耗尽仍超容差抛错；固定暂停不等于连续稳定检测|`custom_components/epson_ef/api.py:777`、`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/const.py:213`|
|资源清理|setup受保护阶段异常/取消回收资源；协调器构造在保护区外，非注册表事务回滚|`custom_components/epson_ef/__init__.py:305`|
|离线验证|11个test文件、209个test_方法定义；包括UT和真实回环HTTP组件级/参考模型测试|`tests/unit/`、`tests/unit/test_protocol_reference.py:56`、`tests/unit/test_entity_behaviors.py:1`|
|真实HA ST|3个test文件、23个test_函数定义；设备由独立模型提供，和UT分进程|`tests/system/`、`tests/system/conftest.py:1`、`tests/system/conftest.py:40`|
|测试组织|unit为离线UT/组件测试，system为真实HA ST，support为可执行模型，fixtures为静态样本；默认pytest仅收集unit|`pytest.ini:3`、`tests/system/pytest.ini:1`、`tests/support/projector.py:20`|
|CI|Python3.13离线；HA2024.12.0/Python3.12及HA2026.12.2/Python3.14；完整lint、9项定向变异、95%合并报告总指标|`.github/workflows/tests.yml:18`、`.github/workflows/tests.yml:25`、`.github/workflows/tests.yml:52`、`tools/check_mutations.py:1`、`.coveragerc:9`|

静态方法数不是功能覆盖、条件覆盖或执行通过证明。覆盖率门禁启用branch采集，95%约束报告总指标，并非语句与分支各95%；9项变异也不是全项目变异覆盖率。模型来源和局限由冻结契约说明，不能用其注入时序代替硬件事实。证据：`.coveragerc:2`、`.coveragerc:9`、`tools/check_mutations.py:77`、`tests/fixtures/pjctl_contract.json:24`。

## 阅读入口

|全局内容|入口|
|-|-|
|组成、依赖和状态所有权|[逻辑视图](architecture_views/logical_view.md)|
|源码组织、依赖、测试矩阵和修改路径|[开发视图](architecture_views/development_view.md)|
|调用、任务、锁、失败分支与时序|[进程视图](architecture_views/process_view.md)|
|宿主、局域网、权限与恢复边界|[部署视图](architecture_views/deployment_view.md)|
|六条核心旅程与四视图追溯|[场景视图](architecture_views/scenario_view.md)|
|现存风险与已实现保障|[风险登记](architecture_views/risk.md)|
|业务能力和跨模块挂钩|[全局功能树](architecture_views/function_tree.yml)|
|跨模块约束与当前设计决策|[六条全局原则](architecture_views/guidelines/) · [六份全局ADR](architecture_views/adrs/)|

|模块ID|职责与代码范围|产物入口|
|-|-|-|
|entry-core|入口、配置流、服务、诊断；身份与HA生命周期|[边界](subsystems/entry-core/boundaries.md) · [设计](subsystems/entry-core/module_design.md) · [功能树](subsystems/entry-core/function_tree.yml) · [风险](subsystems/entry-core/risk.md)|
|pjctl-transport|api.py；HTTP/Digest、语义操作和读取投影|[边界](subsystems/pjctl-transport/boundaries.md) · [设计](subsystems/pjctl-transport/module_design.md) · [功能树](subsystems/pjctl-transport/function_tree.yml) · [风险](subsystems/pjctl-transport/risk.md)|
|state-coordinator|coordinator.py与const.py；快照、调度和具名声明|[边界](subsystems/state-coordinator/boundaries.md) · [设计](subsystems/state-coordinator/module_design.md) · [功能树](subsystems/state-coordinator/function_tree.yml) · [风险](subsystems/state-coordinator/risk.md)|
|entity-platforms|七平台与entity.py；状态投影、语义动作和恢复|[边界](subsystems/entity-platforms/boundaries.md) · [设计](subsystems/entity-platforms/module_design.md) · [功能树](subsystems/entity-platforms/function_tree.yml) · [风险](subsystems/entity-platforms/risk.md)|
|verification-harness|tests（unit/system/support/fixtures）、tools、依赖与CI|[边界](subsystems/verification-harness/boundaries.md) · [设计](subsystems/verification-harness/module_design.md) · [功能树](subsystems/verification-harness/function_tree.yml) · [风险](subsystems/verification-harness/risk.md)|

每模块还保留原有 guidelines/ 与 adrs/ 目录。三个 `superseded` ADR 保留替代关系与历史语义；它们不作为当前未修复缺陷。模块边界与全局依赖相互对应，源码依据见 `custom_components/epson_ef/__init__.py:14`、`custom_components/epson_ef/api.py:18`、`custom_components/epson_ef/coordinator.py:14`、`custom_components/epson_ef/entity.py:9`。

## 功能树合并与双向映射

五模块共 **38 项function**，全局合并为 **33 项**；新增预算、失败、真实HA/模型/变异门禁等细化在function_point/function_spec/function_constraint中表达，不以类名或方法名代替业务能力。六树均保持顶层节点列表及固定五模块ID。代码证据分别位于各function的node_context.code_mapping。

|合并项|模块参与者|业务去重依据|
|-|-|-|
|G-HEALTH|PT-102 + SC-STATE-01|协议探针与协调器快轮共同形成同一健康/电源结果|
|G-DIAGNOSTICS|PT-104 + SC-STATE-02|API去重读取与协调器预算/续读构成同一补读旅程|
|G-FOCUS|PT-106 + EP-06|数值目标直接进入API闭环，成功后提交实测位置|
|G-COLOR-GAIN|SC-STATE-05 + EP-07|单通道实体使用共享整组RGB读改写|
|G-REMOTE-ACTIONS|PT-107 + EP-09|按钮把具名遥控/几何动作交API分派；保留API不意味着曝光实体|

对应调用证据：`custom_components/epson_ef/coordinator.py:153`、`custom_components/epson_ef/coordinator.py:222`、`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/coordinator.py:135`、`custom_components/epson_ef/button.py:51`。全局module_refs/module_functions与模块global_function_refs双向核对；依赖与当前代码映射同步更新，详情见[全局树](architecture_views/function_tree.yml)。

## 生成阶段与维护

|阶段|本轮范围|状态|
|-|-|-|
|A1|逻辑、开发、进程、部署四维度探索与场景/原则/ADR/风险合成|按当前源码重新生成，完成作者Gap Backfill|
|A2|独立全局对抗式评审|沿用用户此前跳过决定，本轮未执行|
|A3|五个既定子系统六类产物、全局树合并和模块挂钩回写|全量更新，保持原目录与标识|
|A4|独立模块对抗式评审|沿用用户此前跳过决定，本轮未执行|

贡献与开发规则见[贡献指南](../../CONTRIBUTING.md)，包括架构先读、手术刀原则、公共层决策、测试和文档同步。指南已摘录公开的架构文档更新步骤与功能树规则，贡献者可直接按现有产物结构维护，无需本地技能或专用脚本。代码变化应同步核对正文、图、风险、接口签名和功能树证据，不能仅批量更新base_commit；源码锚点使用仓库相对路径及行号，文档链接使用相对路径。

<!-- 2026-12-12 维护入口更正：CONTRIBUTING.md 已摘录公开维护规则，移除本地技能与私有脚本要求；未改变代码基线。 -->

作者自检包括：产物路径和元数据、源码指纹、代码引用存在性与行号范围、本地链接/章节锚点、功能树结构、业务依赖和全局/模块双向挂钩。具体要求见[贡献指南的架构文档更新步骤](../../CONTRIBUTING.md#架构文档更新步骤)；结构检查不能替代语义核对、独立评审或现场验收。

## 仍需验证的边界

- 真实HA双版本ST已经存在，但设备是模拟服务；全部固件差异、真实HA+硬件故障组合仍未由这些定义保证。证据：`tests/system/conftest.py:40`、`tests/fixtures/pjctl_contract.json:25`。
- 对焦OFF断网时的物理停止、固件长时间持锁时端到端恢复，以及宿主存储/备份可靠性仍需现场验证。证据：`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/const.py:377`、`custom_components/epson_ef/__init__.py:92`。
- 原始服务白名单缺失、外部写入校准、可选字段陈旧和部分数值恢复校验不足仍是现存边界，不能因更新文档而标成已修复。证据：`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/number.py:322`；见[风险登记](architecture_views/risk.md)。

<!-- 2026-12-12 发布前事实修正：ST入口显式优先加载匹配HA插件，避免HTTP依赖初始化顺序不确定。证据：.github/workflows/tests.yml:51。 -->
