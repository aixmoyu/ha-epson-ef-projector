---
project: "ha-epson-ef-projector"
type: module-design
description: "说明共享快照、字段版本和诊断任务的内部模型，按当前AST核对公开接口与六类冻结描述。区分健康、成功发布、恢复补缺和可选字段新鲜度，以及单项超时停批与批预算取消。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块设计：state-coordinator

## 模块定位与核心职责

协调器拥有可读状态快照及诊断任务；const提供共享目录和实测参数。可回读实体成功后统一commit，不可读状态留在平台恢复属性。模块没有HTTP路由或独立持久化。证据：`custom_components/epson_ef/coordinator.py:26`、`custom_components/epson_ef/const.py:17`。

## 内部架构与分层设计

```text
HA快刷新 → await API.probe_state → 合并快状态 → 返回给HA发布
          └─必要时create_task → 可选单项读 → 合并patch + 通知
实体成功写入 → 无await的commit / restore → 字段修订 + 复制快照 + 通知
RGB实体 → 协调器整组读改写锁 → API写三值 → commit diag
API / 平台 / 入口 → const具名目录及固件参数
```

|组件|职责|实际依赖|证据|
|-|-|-|-|
|Ef50Coordinator|HA调度、健康交接、共享发布与任务所有权|HA + API + asyncio|`custom_components/epson_ef/coordinator.py:26`|
|快照/字段账本|复制根及两分区，拦截较早读覆盖新提交|dict、revision/field_revisions|`custom_components/epson_ef/coordinator.py:61`|
|诊断执行器|后台预算、游标、代际/停止保护、关闭等待|API SlowRead及任务集合|`custom_components/epson_ef/coordinator.py:194`|
|const数据描述|跨消费者共享稳定键/选项/动作|标准库dataclass/Literal|`custom_components/epson_ef/const.py:5`|

无独立DDD领域层、Repository或数据库；调用方向为编排到API、共同消费const。证据：`custom_components/epson_ef/coordinator.py:14`、`custom_components/epson_ef/api.py:18`。

## 核心领域模型与状态机

### 对象关系

每配置项一协调器，持API、data、revision、字段版本字典、RGB锁、当前诊断任务指针、所有未结束诊断任务集合、generation/cursor/remaining/due/observed_state/stopping。data根嵌settings/diag，RGB三实体共享diag.color_gain。此关系是内存模型，不是数据库ER。证据：`custom_components/epson_ef/coordinator.py:35`、`custom_components/epson_ef/coordinator.py:124`、`custom_components/epson_ef/number.py:274`。

### 状态机

|触发/条件|动作及裁决|结果/证据|
|-|-|-|
|快探测不可达|换代取消诊断，抛UpdateFailed|不清空旧快照；`custom_components/epson_ef/coordinator.py:154`|
|快探测命令拒绝|debug记录，按off处理|其他协议错误不被这两个except统一降级；`custom_components/epson_ef/coordinator.py:157`|
|实际电源变化或上次刷新失败|换代、取消当前任务、清游标，记录observed_state|乐观data.state不替代实际观察；`custom_components/epson_ef/coordinator.py:166`|
|每第12快轮或非空settings/diag提交|due置真|root-only提交及空分区不触发该条件；`custom_components/epson_ef/coordinator.py:105`、`custom_components/epson_ef/coordinator.py:171`|
|due、未停止、无当前任务|按实际电源构造计划，create_task|快轮不await整批；`custom_components/epson_ef/coordinator.py:173`|
|单项slow超时/断连|API置阻塞标记，执行器立即return|成功前台产品探活清标记；`custom_components/epson_ef/coordinator.py:228`、`custom_components/epson_ef/api.py:285`|
|8s批预算耗尽/其他批异常|记录日志，finally按remaining保留due|预算取消本身不设置API阻塞标记；`custom_components/epson_ef/coordinator.py:215`、`custom_components/epson_ef/coordinator.py:236`|
|shutdown|stopping置真→换代取消→取消并gather集合→父类shutdown|API会话由入口随后关闭；`custom_components/epson_ef/coordinator.py:248`、`custom_components/epson_ef/__init__.py:333`|

## 关键工作流与算法实现

1. **成功提交**：patch→revision递增→标记root键或分区字段版本→基于最新data复制合并→通知。整个callback无await，不调用async_set_updated_data，不改变last_update_success或轮询计时。非空diag单独提交也置诊断due。证据：`custom_components/epson_ef/coordinator.py:86`。
2. **多来源旧读合并**：快轮开始和诊断批启动记录revision；合并读取返回时，字段版本 `<= poll_revision` 才接受，等于时允许新读校准，只有读取开始后本地提交的同字段受保护。root/settings/diag分别记版本，读结果发布不递增本地提交账本；不是服务器测量时间排序，也不永久压住后续新读。复制仅覆盖根和两个分区，非任意深拷贝。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:149`、`custom_components/epson_ef/coordinator.py:203`。
3. **后台诊断**：API去重计划唤醒27条、待机1条；cursor在await前推进，remaining先减，避免同一失败早项反复饿死后项。批预算8s、每POST尝试传2s、正常单项后暂停0.2s；有patch前检查阻塞信号、generation与stopping，合并后通知。剩余项在finally置due，后续快轮调度。证据：`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/const.py:380`。
4. **两种超时分开**：read_slow_state遇EpsonApiTimeout/Unavailable置slow_read_blocked，本批立即停；成功probe_state产品探活清标记。外层asyncio.timeout的预算取消并不等同于该API异常分支，不保证设置标记；客户端任何超时/取消都不撤销固件cmdlock中的Binder调用。证据：`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:509`、`custom_components/epson_ef/coordinator.py:215`、`custom_components/epson_ef/coordinator.py:228`。
5. **代际与关闭**：invalidate取消当前指针任务并立即清指针，但取消中的任务保留在集合；done回调才移除。旧任务发布前检查generation/停止标记，其finally仅在代际一致时更新due，且仅当前任务能清其指针。shutdown取消并等待集合，随后调用父类关闭。证据：`custom_components/epson_ef/coordinator.py:184`、`custom_components/epson_ef/coordinator.py:207`、`custom_components/epson_ef/coordinator.py:230`、`custom_components/epson_ef/coordinator.py:248`。
6. **RGB整组更新**：锁覆盖缓存三值读取、替换一通道、await整组写入及diag-only提交；无恰好三个可解析整数时拒写，0 0 0合法。公开方法未单独校验channel范围或数值0–255，生产调用依赖目录channel0/1/2。证据：`custom_components/epson_ef/coordinator.py:124`、`custom_components/epson_ef/coordinator.py:135`、`custom_components/epson_ef/const.py:275`。

## 设计模式

|模式/结构|解决的问题|边界|证据|
|-|-|-|-|
|复制快照＋字段版本|本地成功提交被更早网络读取覆盖|仅本地提交先后，不是外部设备事务或读结果全排序|`custom_components/epson_ef/coordinator.py:61`|
|任务所有权＋代际隔离|换电源/重连后的旧读发布及卸载残留|跟踪取消中任务；不证明固件调用被取消|`custom_components/epson_ef/coordinator.py:184`、`custom_components/epson_ef/coordinator.py:248`|
|具名不可变声明|消费者依赖位置元组宽度/顺序|容器仍是tuple，但元素字段必须按名访问|`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/api.py:490`|

## 数据设计

### 快照、账本与缓存策略

- data根含state/product/standby_mode、灯时及测量时间；settings/diag为字符串键分区。root版本键为 `(key,)`，分区为 `(section,field)`，仅commit写账本。证据：`custom_components/epson_ef/coordinator.py:23`、`custom_components/epson_ef/coordinator.py:107`、`custom_components/epson_ef/coordinator.py:161`。
- 可选读取失败保留旧字段，无统一TTL、过期清除或来源标签。灯时记录measured_at；灯时/距离平台的stale主要依电源状态，不能泛称所有property有实时新鲜度保证。证据：`custom_components/epson_ef/coordinator.py:65`、`custom_components/epson_ef/coordinator.py:164`、`custom_components/epson_ef/sensor.py:57`、`custom_components/epson_ef/sensor.py:95`。
- 无本模块磁盘库/DDL。恢复由平台读取HA RestoreEntity，再调用仅补缺接口；键存在即不恢复，包括存在但内容不可解析的情况。本接口不校验有限性/范围；数值平台当前也只float转换，详见[实体模块](../entity-platforms/module_design.md)。证据：`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:143`。

### 具名描述签名（实际AST）

以下6类均为 `@dataclass(frozen=True, slots=True, kw_only=True)`；表列构造字段，不使用位置解包。证据：`custom_components/epson_ef/const.py:9`。

|类型|字段签名|证据|
|-|-|-|
|`SelectOption`|`value: str, label: str`|`custom_components/epson_ef/const.py:10`|
|`SettingDefinition`|`key: str, get_command: str, set_command: str, options: tuple[SelectOption, ...] = ()`|`custom_components/epson_ef/const.py:18`|
|`AmbientSwitchDefinition`|`key: str, icon: str, kind: int`|`custom_components/epson_ef/const.py:28`|
|`AmbientModeDefinition`|`label: str, mode: int`|`custom_components/epson_ef/const.py:37`|
|`ColorGainDefinition`|`key: str, icon: str, channel: int`|`custom_components/epson_ef/const.py:45`|
|`ButtonDefinition`|`key: str, icon: str, action: Literal['key', 'auto_focus', 'zoom', 'shift'], keycode: int = 0, direction: int = 0, dx: int = 0, dy: int = 0`|`custom_components/epson_ef/const.py:54`|

五份实体装配目录为 WRITABLE_SWITCHES 6、WRITABLE_SELECTS 3、AMBIENT_LIGHT_SWITCHES 3、COLOR_GAIN_CHANNELS 3、BUTTON_DEFS 10，合计25实体；AMBIENT_MODE_OPTIONS的4项只是一个选择器的选项。证据：`custom_components/epson_ef/const.py:100`、`custom_components/epson_ef/const.py:141`、`custom_components/epson_ef/const.py:220`、`custom_components/epson_ef/const.py:241`、`custom_components/epson_ef/const.py:275`、`custom_components/epson_ef/const.py:349`。

## 接口契约

### 外部接口

无HTTP路由。HA调用受保护的 `async _async_update_data(self) -> dict[str, Any]`，先await快探针，再按条件启动后台读取，最后返回复制合并快照。不可达转UpdateFailed，命令拒绝按off，其他异常按实际传播。证据：`custom_components/epson_ef/coordinator.py:148`。

### 内部公共接口（实际AST逐签名）

构造器 `Ef50Coordinator(hass: HomeAssistant, api: EpsonApi, poll_interval: int) -> None` 将秒数交给HA调度，初始化账本、锁和任务状态；本层不再次校验间隔。下列5项为本类定义的公开接口，继承HA接口不重复列入。证据：`custom_components/epson_ef/coordinator.py:35`。

|签名|契约|证据|
|-|-|-|
|`async_commit_state(*, settings: dict[str, str] \| None=None, diag: dict[str, str] \| None=None, **values: Any) -> None`|同步callback，无await；复制发布、记字段版本和通知，不改变健康/轮询计时；非空settings或diag置due。|`custom_components/epson_ef/coordinator.py:86`|
|`async_restore_setting(key: str, value: str) -> None`|同步callback；仅settings缺键时commit，无范围/有限性/来源校验；键已存在即不覆盖。|`custom_components/epson_ef/coordinator.py:118`|
|`color_gain() -> tuple[int, int, int] \| None`|property；恰好三个可解析整数则返回三元组，否则None；无0–255或新鲜度校验。|`custom_components/epson_ef/coordinator.py:124`|
|`async async_set_color_gain_channel(channel: int, value: int) -> None`|锁内读取当前RGB、改通道、await整组写、成功后diag-only提交；未知/格式坏三值拒写。|`custom_components/epson_ef/coordinator.py:135`|
|`async async_shutdown() -> None`|stopping置真、换代取消，取消并gather所有未结束诊断，再await父类shutdown。|`custom_components/epson_ef/coordinator.py:248`|

### 配置接口

|名称|当前值/作用|约束及责任|证据|
|-|-|-|-|
|poll_interval|入口options优先注入；默认15s|HA按seconds调度，不保证每15s完成一次；协调器不再验证输入|`custom_components/epson_ef/__init__.py:284`、`custom_components/epson_ef/coordinator.py:35`、`custom_components/epson_ef/const.py:73`|
|DIAGNOSTIC_EVERY_N_POLLS|12快轮|计数触发补读，不是严格每180s保证；唤醒/重连/提交可提前due|`custom_components/epson_ef/const.py:310`、`custom_components/epson_ef/coordinator.py:166`|
|BATCH_TIMEOUT / REQUEST_TIMEOUT / READ_PAUSE|8.0 / 2.0 / 0.2秒|批预算和每POST尝试预算不同；认证可增加尝试，外层批取消不等同slow标记|`custom_components/epson_ef/const.py:380`、`custom_components/epson_ef/coordinator.py:215`|
|设备/曝光常量|端口默认8080；光源50–100步5、计时1–24、对焦0–264容差3、RGB0–255、氛围0–100|这些是声明/注释中的值域，不代表所有写入口或恢复值都有强校验，也不是全固件保证|`custom_components/epson_ef/const.py:72`、`custom_components/epson_ef/const.py:176`、`custom_components/epson_ef/const.py:200`、`custom_components/epson_ef/const.py:235`、`custom_components/epson_ef/const.py:272`|
|POWER_CONFIRM_TIMEOUT|HA电源确认45s，API方法默认10s|常量由媒体播放器消费，协调器不拥有整个电源动作预算|`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/media_player.py:159`|

### 错误码与异常定义

|类型/场景|处理|边界及证据|
|-|-|-|
|EpsonApiUnavailable|快轮换代并转UpdateFailed|不清空已有字段；`custom_components/epson_ef/coordinator.py:154`|
|EpsonApiCommandFailed|快探测按off；RGB无可解析当前值向实体上抛|两种上下文不同；`custom_components/epson_ef/coordinator.py:140`、`custom_components/epson_ef/coordinator.py:157`|
|TimeoutError（批预算）|记录预算到期，finally清指针并按remaining置due|不直接置整机离线或API阻塞标记；`custom_components/epson_ef/coordinator.py:236`|
|其他诊断Exception|记录异常，finally清理，剩余项待调度|CancelledError不在此通用捕获中，取消仍执行finally；`custom_components/epson_ef/coordinator.py:240`|
|参数/结构错误|方法不提供通用校验器|非法channel、非字符串快照等可按实际抛原生异常，不能声称统一API错误；`custom_components/epson_ef/coordinator.py:124`、`custom_components/epson_ef/coordinator.py:143`|

## 开发指南

### 洞察

成功提交、在线健康、实际电源观察、字段新鲜度是四个不同状态。commit仅发布本地已知值；observed_state与data.state分开，可选失败保留旧值。证据：`custom_components/epson_ef/coordinator.py:93`、`custom_components/epson_ef/coordinator.py:166`。

### 扩展指南

新增可读能力同步const目录、API投影、平台/翻译；新增不可读能力保持平台假定状态。危险typed变体不专门实现，但raw可旁路，set_ambient_mode也不拒绝11；不能把曝光目录当全局安全白名单。证据：`custom_components/epson_ef/const.py:228`、`custom_components/epson_ef/const.py:315`、`custom_components/epson_ef/api.py:604`、`custom_components/epson_ef/services.py:72`。

### 风格与约定

共享状态按字段commit，禁止平台原地改data；后台任务登记集合，发布前保护代际/停止，关闭时等待。const元素按名访问，保留已推翻实测注释。证据：`custom_components/epson_ef/coordinator.py:27`、`custom_components/epson_ef/coordinator.py:207`、`custom_components/epson_ef/coordinator.py:230`、`custom_components/epson_ef/const.py:189`。

### 设计哲学

优先保护本地一致性和有预算降级；不将客户端task分离当固件隔离、不将恢复值当实时读数、不将UI范围当通用验证。证据：`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/const.py:377`。

### 修改检查清单

- [ ] 核对等于revision仍接受、diag-only due、空提交与零RGB；已有条件断言入口 `tests/unit/test_coordinator_conditions.py:18`、`tests/unit/test_coordinator_conditions.py:31`、`tests/unit/test_coordinator_conditions.py:42`。
- [ ] 核对批取消与单项超时、generation/stopping、集合回收；当前实现 `custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/coordinator.py:248`。
- [ ] 本页仅生成者源码核对，沿用先前跳过独立评审的决定；未经独立验证，测试与真机结果以实际记录为准。
