---
project: "ha-epson-ef-projector"
type: view
description: "按配置项重建 HA 接入、状态协调、协议客户端和七类实体的依赖及状态边界。五个子系统是维护分组，验证层包括独立 HTTP 模型与真实 HA 双版本系统测试，模型不等同于设备物理行为验收。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 逻辑视图

## 代码结构与模块划分

装配单元是一个 HA 配置项：入口创建一个 `EpsonApi` 和一个 `Ef50Coordinator`，将其与身份信息放入 `hass.data[DOMAIN][entry_id]`，再转发七个平台。正常卸载成功后停止协调器、关闭 API，最后一项移除服务；产品/身份和首刷新后的受保护装配阶段，在异常或取消时回收资源；协调器构造处于这两段保护区之间，并非任意setup失败都被覆盖。证据：`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/__init__.py:294`、`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:329`。

```text
custom_components/epson_ef/                唯一生产集成包
  entry-core                             配置/装配/身份/服务/诊断
    ├─ 创建 pjctl-transport               EpsonApi
    ├─ 创建 state-coordinator             Ef50Coordinator + const 声明
    └─ 转发 entity-platforms              EpsonEntity + 七个平台

entity-platforms ──读快照、提交成功写入──> state-coordinator
entity-platforms ──语义操作─────────────> pjctl-transport
state-coordinator ──快探测、可选补读────> pjctl-transport
pjctl-transport ──HTTP/Digest───────────> 投影仪 /api/pjctl
const.py ──具名契约和固件约束──────────> 各生产消费者

verification-harness                     生产模块不反向依赖
  tests/{unit,system,support,fixtures}/ + tools/ + CI/依赖配置
    ├─ 离线替身、冻结协议基准、回环 HTTP 模型
    └─ 真实 HA 配置项/状态机/注册表/服务测试
```

图的生产调用依据：`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/api.py:173`；验证依据：`tests/unit/test_protocol_reference.py:18`、`tests/support/projector.py:288`、`tests/system/conftest.py:65`、`.github/workflows/tests.yml:25`。`const.py` 只依赖标准库，不是独立运行服务：`custom_components/epson_ef/const.py:5`。

|模块 ID|代码范围与职责|边界证据|
|-|-|-|
|`entry-core`|入口、配置流、服务、诊断；接入 HA 生命周期，维护身份和注册表迁移，提供管理员原始入口|`custom_components/epson_ef/__init__.py:81`；`custom_components/epson_ef/config_flow.py:37`；`custom_components/epson_ef/services.py:47`；`custom_components/epson_ef/diagnostics.py:22`|
|`pjctl-transport`|`api.py`；HTTP/Digest、响应校验、语义操作、去重读取计划与分区 patch|`custom_components/epson_ef/api.py:92`；`custom_components/epson_ef/api.py:173`；`custom_components/epson_ef/api.py:480`；`custom_components/epson_ef/api.py:503`|
|`state-coordinator`|协调器与 `const.py`；可读快照、字段修订、诊断调度及具名不可变目录|`custom_components/epson_ef/coordinator.py:26`；`custom_components/epson_ef/coordinator.py:61`；`custom_components/epson_ef/const.py:17`|
|`entity-platforms`|公共基类与七个平台；身份/设备元数据、状态投影、输入校验、语义调用与 HA 错误转换|`custom_components/epson_ef/entity.py:13`；`custom_components/epson_ef/__init__.py:25`；`custom_components/epson_ef/number.py:226`|
|`verification-harness`|离线测试、独立模型/样本、真实 HA 系统测试、设备工具及 CI；生产模块没有反向导入此组|`tests/unit/test_protocol_reference.py:18`；`tests/support/projector.py:1`；`tests/system/conftest.py:1`；`tools/check_mutations.py:1`；`.github/workflows/tests.yml:18`|

生产目录静态统计为 **15 个 Python 文件、3 352 行**（`custom_components/epson_ef/*.py`，包括空行和注释）；七平台声明合计 **35 实体**。真实 HA 系统测试也有35实体断言，存在断言不等于本轮执行通过。装配范围：`custom_components/epson_ef/__init__.py:25`；断言：`tests/system/test_lifecycle.py:31`。

|平台|数量与组成|装配和声明证据|
|-|-|-|
|media_player|1|`custom_components/epson_ef/media_player.py:30`|
|sensor|2：光源时长、投影距离|`custom_components/epson_ef/sensor.py:22`|
|binary_sensor|1：连通性|`custom_components/epson_ef/binary_sensor.py:18`|
|switch|10：6 设置、3 氛围开关、1 测试图案|`custom_components/epson_ef/switch.py:29`；`custom_components/epson_ef/const.py:100`；`custom_components/epson_ef/const.py:220`|
|select|4：3 设置、1 氛围模式|`custom_components/epson_ef/select.py:25`；`custom_components/epson_ef/const.py:142`|
|number|7：光源、定时器、对焦、氛围亮度、3 RGB 通道|`custom_components/epson_ef/number.py:41`；`custom_components/epson_ef/const.py:275`|
|button|10：具名目录动作|`custom_components/epson_ef/button.py:17`；`custom_components/epson_ef/const.py:349`|

### 模块依赖矩阵

下表描述实际导入和对象调用，没有构建系统强制的端口隔离。API 导入 `const`，不导入协调器；`const` 归于 `state-coordinator`，所以模块汇总中的 `pjctl-transport → state-coordinator` 仅指契约依赖。证据：`custom_components/epson_ef/api.py:18`、`custom_components/epson_ef/coordinator.py:14`。

|模块名|当前依赖|限制或例外|证据|
|-|-|-|-|
|`entry-core`|API、协调器、常量、HA；运行时转发平台|配置流引用包入口身份 helper，入口不反向导入配置流；服务经 `hass.data` 取 API|`custom_components/epson_ef/__init__.py:14`；`custom_components/epson_ef/config_flow.py:13`；`custom_components/epson_ef/services.py:23`|
|`pjctl-transport`|标准库、aiohttp、常量|零 HA import；不依赖实体或协调器|`custom_components/epson_ef/api.py:3`；`custom_components/epson_ef/api.py:16`；`custom_components/epson_ef/api.py:18`|
|`state-coordinator`|具体 API、HA 调度、常量；常量仅依赖标准库|没有 Repository/协议 Port 抽象|`custom_components/epson_ef/coordinator.py:10`；`custom_components/epson_ef/coordinator.py:14`；`custom_components/epson_ef/const.py:5`|
|`entity-platforms`|HA、公共基类、协调器、常量及部分 API 异常类型|操作可直接调用 `coordinator.api`；RGB 读改写由协调器编排|`custom_components/epson_ef/entity.py:5`；`custom_components/epson_ef/select.py:87`；`custom_components/epson_ef/coordinator.py:135`|
|`verification-harness`|生产代码与测试框架；独立服务模型仅依赖标准库/aiohttp/冻结 JSON|UT/ST 使用隔离进程；独立模型不从生产声明生成预期值|`tests/support/projector.py:1`；`tests/support/projector.py:18`；`tests/system/conftest.py:1`；`.github/workflows/tests.yml:48`|

对生产包相对导入的静态检查未发现循环：基础链为 `const ← api ← coordinator ← entity ← platforms`，入口额外依赖服务，配置流单向引用入口 helper；这是当前结构，不是自动架构门禁。证据：`custom_components/epson_ef/const.py:5`、`custom_components/epson_ef/api.py:18`、`custom_components/epson_ef/coordinator.py:14`、`custom_components/epson_ef/entity.py:9`、`custom_components/epson_ef/config_flow.py:13`、`custom_components/epson_ef/__init__.py:14`。

## DDD 架构分层

本节保留模板名称，映射实际 HA 适配结构。代码没有独立领域聚合、Repository Port 或领域事件；HA Entity 是平台对象。可读状态是协调器字典快照，身份持久化使用 HA `Store`，不由命名推导 DDD 仓储。证据：`custom_components/epson_ef/entity.py:13`、`custom_components/epson_ef/coordinator.py:26`、`custom_components/epson_ef/__init__.py:92`。

```text
HA 接入与投影：config_flow / services / diagnostics / 七个平台
      │ 具体 Python 调用
      ├─ 装配与共享状态编排：__init__ / coordinator
      │       │
      └───────┴─ 协议适配：EpsonApi → aiohttp → 设备固件
声明契约：const ← 各层按需导入
验证适配：HA 替身、独立 HTTP 模型、真实 HA fixtures → 生产对象图
```

图表示责任，不是严格单向调用：实体直接调用语义 API，协调器处理共享快照及 RGB 锁。证据：`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/coordinator.py:135`、`tests/system/conftest.py:65`。

### 架构层因果关系

|责任层|当前行为与原因|边界及限制|证据|
|-|-|-|-|
|HA 接入与表示|配置流读取产品/序列号去重和重配核验；实体投影快照并校验输入|平台仍持有操作锁、输入规则和恢复状态，并非无逻辑 DTO|`custom_components/epson_ef/config_flow.py:37`；`custom_components/epson_ef/config_flow.py:97`；`custom_components/epson_ef/select.py:82`；`custom_components/epson_ef/media_player.py:174`|
|共享状态编排|复制快照；成功写入记录字段修订并通知；晚于读开始的提交不被该读覆盖|不改变轮询健康；恢复仅补缺失；raw 请求不自动提交|`custom_components/epson_ef/coordinator.py:61`；`custom_components/epson_ef/coordinator.py:86`；`custom_components/epson_ef/coordinator.py:118`；`custom_components/epson_ef/services.py:64`|
|诊断调度|后台去重计划，唤醒27条、待机1条；每批8s、每 POST 尝试2s、读间0.2s，保留续读游标|超时/网络失败设置阻止标志并立即停批；成功前台产品探测解除阻止。客户端取消不代表固件 Binder 调用释放 `cmdlock`|`custom_components/epson_ef/api.py:480`；`custom_components/epson_ef/api.py:509`；`custom_components/epson_ef/api.py:285`；`custom_components/epson_ef/coordinator.py:210`；`custom_components/epson_ef/const.py:374`|
|协议适配|统一 payload、Digest、结构/错误校验和语义动作；size 精确使用空格 split 的 token 数|便利读可降级；底层 request 仍抛错；原始服务是显式旁路|`custom_components/epson_ef/api.py:173`；`custom_components/epson_ef/api.py:196`；`custom_components/epson_ef/api.py:217`；`custom_components/epson_ef/api.py:381`|
|声明契约|冻结、仅关键词构造的描述对象连接实体键、命令、选项和动作|静态目录；固件未确认语义不会自动变成可写实体|`custom_components/epson_ef/const.py:17`；`custom_components/epson_ef/const.py:54`；`custom_components/epson_ef/const.py:89`|
|验证适配|伪会话/替身检查本地分支；独立模型经真实回环 HTTP 检查协议；ST 接入真实 HA|模型时序及故障是注入场景；测试与 CI 配置不能证明本轮或远端执行通过|`tests/unit/test_api.py:64`；`tests/unit/test_protocol_reference.py:56`；`tests/fixtures/pjctl_contract.json:24`；`tests/system/test_lifecycle.py:31`；`.github/workflows/tests.yml:25`|

可回读状态由协调器发布；无读通路的氛围设置使用各自 `RestoreEntity` 和 `assumed_state`，成功写入才改变本地假定值；静音保留本地恢复与盲切换比较。证据：`custom_components/epson_ef/coordinator.py:27`、`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/switch.py:133`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/media_player.py:39`、`custom_components/epson_ef/media_player.py:203`。

操作互斥有4把锁：媒体电源、媒体静音、API 对焦、协调器 RGB；没有全局 HTTP 请求锁。45s仅约束 `wait_for_state` 确认阶段内的探测和重试，初始探测、按键、后续刷新在外；未确认时刷新后抛 HA 错误。对焦 OFF 使用独立任务和 shield 抵御重复取消，耗尽且超容差会抛错；网络失败仍不能证明机械停止。证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/coordinator.py:51`、`custom_components/epson_ef/api.py:110`、`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:803`。

### 领域边界划分（Bounded Context Map）

五模块是同一 HA 进程中的维护分组，共享配置项对象图和快照字段，不是独立 DDD 限界上下文。组间是 Python await/callback；raw 响应使用 HA 总线，不是领域事件协议。证据：`custom_components/epson_ef/__init__.py:294`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/services.py:75`。

|调用方|被调用方|集成方式|转换或隔离位置|证据|
|-|-|-|-|-|
|`entry-core`|协议、协调器、平台|配置项装配、HA 平台转发|身份 helper、HA Store/注册表适配；失败统一清理|`custom_components/epson_ef/__init__.py:81`；`custom_components/epson_ef/__init__.py:270`|
|`entity-platforms`|协调器与 API|读快照、调用语义方法、提交成功状态|公共身份元数据及平台 HA 错误转换|`custom_components/epson_ef/entity.py:22`；`custom_components/epson_ef/select.py:82`|
|`state-coordinator`|`pjctl-transport`|快探测、读取计划、分区 patch|ReadTarget 投影；revision/generation 合并|`custom_components/epson_ef/api.py:74`；`custom_components/epson_ef/api.py:503`；`custom_components/epson_ef/coordinator.py:210`|
|管理员服务|`pjctl-transport`|send_key/raw 直达 API；raw 发布响应事件|admin 包装器管授权，无命令白名单或语义锁|`custom_components/epson_ef/services.py:15`；`custom_components/epson_ef/services.py:51`；`custom_components/epson_ef/services.py:64`；`custom_components/epson_ef/services.py:80`|
|`verification-harness`|生产组|替身、独立 HTTP 服务、真实 HA fixtures|冻结契约独立于生产声明；UT/ST 隔离进程|`tests/support/projector.py:1`；`tests/system/conftest.py:1`；`.github/workflows/tests.yml:48`|

## 领域映射

|责任边界|模块路径|核心对象/数据|上下游关系与限制|证据|
|-|-|-|-|-|
|配置、身份与运维|`entry-core`|ConfigEntry、身份 Store、条目对象映射|接入 HA、装配生产组；身份迁移是顺序更新，没有跨注册表事务回滚|`custom_components/epson_ef/__init__.py:92`；`custom_components/epson_ef/__init__.py:129`；`custom_components/epson_ef/__init__.py:294`|
|设备协议|`pjctl-transport`|EpsonApi、SlowRead、ReadTarget、API 异常|消费常量，面向具体 pjctl；不依赖 HA|`custom_components/epson_ef/api.py:18`；`custom_components/epson_ef/api.py:46`；`custom_components/epson_ef/api.py:74`|
|可读状态和声明|`state-coordinator`|根/settings/diag 快照、修订、读取代际和目录|消费 API，向平台发布；失败字段保留最后已知值|`custom_components/epson_ef/coordinator.py:23`；`custom_components/epson_ef/coordinator.py:49`；`custom_components/epson_ef/coordinator.py:61`|
|用户控制与投影|`entity-platforms`|EpsonEntity、七平台、假定/恢复状态|消费快照和语义客户端；按钮及连通性有可用性例外|`custom_components/epson_ef/entity.py:13`；`custom_components/epson_ef/button.py:47`；`custom_components/epson_ef/binary_sensor.py:41`|
|验证和排查|`verification-harness`|冻结协议 JSON、Projector/PjctlServer、测试 fixtures、工具/CI|HA2024.12.0与2026.12.2矩阵、变异门禁已配置；模型不证明所有固件和物理行为|`tests/fixtures/pjctl_contract.json:24`；`tests/support/projector.py:288`；`.github/workflows/tests.yml:22`；`.github/workflows/tests.yml:30`|

Gap Backfill 自检：已对齐模块结构、依赖矩阵、分层、层间原因、边界图与领域映射；用实际对象替代不存在的 DDD 抽象，已补读独立模型、真实 HA 装配及超时停批路径。本文属于生成核对，未经独立评审，没有新增测试或远端 CI 执行声明。[待确认: 实际网络故障下机械停止及不同固件时序是否符合模型场景。] 证据边界：`tests/fixtures/pjctl_contract.json:25`、`custom_components/epson_ef/api.py:770`、`custom_components/epson_ef/const.py:74`。
