---
project: ha-epson-ef-projector
type: view
description: "描述 HA 宿主、局域网投影仪和验证环境的部署边界。区分真实 HA 加模拟设备的系统测试与物理设备验收，并列出故障恢复的实际保证。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 部署视图

## 1. 全局部署拓扑

```text
HA 用户 / 自动化 → 配置项、实体平台、管理员服务
  → 每配置项的协调器与 EpsonApi
    → 局域网 HTTP Digest POST /api/pjctl
      → 投影仪 WebApiSrv → Binder / 设备引擎
HA Store / 注册表 / RestoreEntity ← 身份与可恢复状态
HA 诊断下载 / Python 日志 ← 运行快照与故障记录

CI：离线 UT 或真实 HA ST → 独立回环 HTTP 设备模型
人工设备工具 → EpsonApi → 显式指定地址的投影仪
```

生产拓扑来自装配入口和协议客户端；固件全局命令锁是代码注释记录的逆向结论。独立 HTTP 服务是验证单元，不是生产部署新增服务。诊断和普通日志是本集成已有运维出口。证据：`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/api.py:103`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/diagnostics.py:22`、`custom_components/epson_ef/coordinator.py:236`、`tests/system/conftest.py:40`、`tests/support/projector.py:288`。

## 2. 运行时单元与资源配置

### 2.1 单元划分与调度

|单元|职责与数量|资源和生命周期边界|证据|
|-|-|-|-|
|HA 集成|每已加载配置项一个 API 和协调器，转发七平台|后台诊断是进程内任务，关闭时等待其结束|`custom_components/epson_ef/__init__.py:25`、`custom_components/epson_ef/__init__.py:274`、`custom_components/epson_ef/coordinator.py:248`|
|快轮询|每协调器按配置间隔探测活性/电源|默认15s；配置流和 options 允许5–300s，不是响应延迟上限|`custom_components/epson_ef/const.py:73`、`custom_components/epson_ef/config_flow.py:73`、`custom_components/epson_ef/config_flow.py:166`、`custom_components/epson_ef/coordinator.py:45`|
|可选诊断|每协调器至多一个当前批次；取消中的旧任务仍被跟踪|每批8s、每 POST 尝试2s、读间0.2s；未完成读计划后续续读，网络超时提前停批|`custom_components/epson_ef/coordinator.py:173`、`custom_components/epson_ef/coordinator.py:194`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/const.py:380`|
|投影仪 HTTP 服务|按配置地址接收 pjctl 命令|Binder 调用持有全局 cmdlock；客户端超时不能撤销设备调用|`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/const.py:377`|
|验证进程|UT 和真实 HA ST 分进程运行；两个 HA 矩阵|两个测试 job 均有 20 分钟上限，不是设备延迟承诺|`.github/workflows/tests.yml:10`、`.github/workflows/tests.yml:27`、`.github/workflows/tests.yml:48`|
|设备工具|人工启动独立客户端|host 由参数或 EPSON_HOST 提供，支持 --port；结束关闭会话|`tools/diagnose_state.py:40`、`tools/diagnose_state.py:64`、`tools/verify_full.py:108`、`tools/verify_full.py:133`|

仓库没有 CPU、内存、并发设备数上限或自动扩缩配置；创建配置项的代码不能推导现场容量和 SLA。证据：`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/__init__.py:329`。

### 2.2 部署制品与关键资源

|资源|位置与契约|证据|
|-|-|-|
|集成源码|custom_components/epson_ef；版本 0.1.0、local_polling、额外 requirements 为空|`custom_components/epson_ef/manifest.json:13`、`custom_components/epson_ef/manifest.json:15`、`custom_components/epson_ef/manifest.json:16`|
|HACS 契约|最低 HA 2024.12.0；声明与运行时验证分别核对|`hacs.json:3`、`.github/workflows/tests.yml:30`|
|身份存储|Store 键 epson_ef.<entry_id>.identity；无序列号时固定最初地址前缀，发现序列号后迁移注册表，再保存序列号身份|`custom_components/epson_ef/__init__.py:37`、`custom_components/epson_ef/__init__.py:92`、`custom_components/epson_ef/__init__.py:109`|
|实体恢复|RestoreEntity 读取支持的历史值，可读设置仅补缺失快照项；各类校验并不相同|`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:322`|
|认证常量|Digest 值由固件公共内置；不是本项目每用户生成的密钥|`custom_components/epson_ef/const.py:79`、`custom_components/epson_ef/api.py:145`|

工作流未定义本仓库的容器构建、签名包或生产部署步骤；hassfest/HACS 是资源与安装契约校验。证据：`.github/workflows/tests.yml:11`、`.github/workflows/hassfest.yml:11`、`.github/workflows/hacs.yml:11`。

## 3. 隔离边界与访问控制

```text
HA 权限域
  实体动作 → 平台语义校验/操作锁
  管理员、无 user_id 自动化 → raw/send_key 管理服务
                │
                ▼
宿主与局域网边界（实际网络隔离由部署环境提供）
  HTTP + 固件公共 Digest → 投影仪 pjctl
```

图中的权限来自服务注册与注释，网络协议来自客户端 URL；不是宿主网络策略清单。证据：`custom_components/epson_ef/services.py:15`、`custom_components/epson_ef/services.py:80`、`custom_components/epson_ef/api.py:103`。

|来源→目标|接口|保护与限制|证据|
|-|-|-|-|
|HA 实体→设备|语义 API|值域映射；电源、静音、RGB、对焦各自保护完整操作，不是全局 HTTP 串行|`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/coordinator.py:135`、`custom_components/epson_ef/api.py:735`|
|HA raw/send_key→设备|管理员服务|有 user_id 时经 admin 包装器；代码注释保留无用户身份自动化按 HA 语义放行。没有命令安全白名单，不参与实体的电源/静音/对焦/RGB语义锁或成功状态提交|`custom_components/epson_ef/services.py:15`、`custom_components/epson_ef/services.py:51`、`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/services.py:80`；真实 HA 权限测试入口：`tests/system/test_lifecycle.py:81`|
|宿主→投影仪|HTTP，默认端口 8080|Digest 不提供 TLS，凭据为公共固件值；局域网访问隔离由部署环境承担|`custom_components/epson_ef/const.py:72`、`custom_components/epson_ef/const.py:79`、`custom_components/epson_ef/api.py:103`|
|诊断→支持附件|按键名脱敏|host/base_id/serial 脱敏，仅导出认证缓存布尔值；raw 服务事件不是此脱敏出口|`custom_components/epson_ef/diagnostics.py:15`、`custom_components/epson_ef/diagnostics.py:22`、`custom_components/epson_ef/services.py:75`|

服务不指定 entity_id 时选首个已加载项；多设备自动化需要明确目标。代码没有跨配置项的设备操作锁或请求配额。证据：`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/services.py:39`、`custom_components/epson_ef/api.py:110`。

## 4. 入口路径与流量调度

### 4.1 入口路由规则

|入口|路径与故障处理|证据|
|-|-|-|
|配置/重配|产品和身份校验、地址或序列号去重；已知序列号时拒绝不同设备|`custom_components/epson_ef/config_flow.py:37`、`custom_components/epson_ef/config_flow.py:80`|
|options|保存轮询间隔；装配时 options 优先，更新监听器重载已加载配置项|`custom_components/epson_ef/config_flow.py:148`、`custom_components/epson_ef/__init__.py:285`、`custom_components/epson_ef/__init__.py:304`、`custom_components/epson_ef/__init__.py:325`|
|加载|探活/身份→旧实体清理→首刷新→七平台→服务/监听器；异常和取消清理资源|`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/__init__.py:305`|
|轮询|快探测发布健康/电源，可选诊断后台分批读取；失败字段结转旧值|`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/coordinator.py:210`|
|慢读故障|超时或不可达标记 blocked 并停批；成功前台产品探活后恢复准入|`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:503`、`custom_components/epson_ef/coordinator.py:225`|
|电源|操作锁内探测→必要时盲切换→确认→刷新；未确认刷新后报错|`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`|
|原始服务|指定实体经注册表找配置项；省略取首个已加载项；raw请求成功或捕获异常后发布 epson_ef_response，无 request_id/持久投递|`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/services.py:39`、`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/services.py:75`|

HA 的 45s 只约束确认阶段（包含其 HTTP 和重试），不包含前置探测、按键与后续刷新；API wait_for_state 的默认参数仍为 10s。慢读停批不能撤销持有固件锁的 Binder 调用；快探测自身仍没有整轮总预算。证据：`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:174`。

### 4.2 客户端缓存与回压

|数据/工作|缓存或缓冲|失效、回压及限制|证据|
|-|-|-|-|
|Digest challenge|API 实例内保存 nonce/realm/qop 与计数|401刷新；超时和 aiohttp 网络错误清除；不提供 TLS 或每安装独享凭据|`custom_components/epson_ef/api.py:106`、`custom_components/epson_ef/api.py:237`、`custom_components/epson_ef/api.py:244`|
|可读快照|协调器内存字典，复制合并根/settings/diag|字段修订挡旧读；失败不替换旧值，不保证新鲜度|`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/api.py:503`|
|可选读取|当前任务、游标、剩余项与代际|超时停批；成功前台探测恢复可选准入；旧代结果不能发布。没有跨服务/实体的全局队列|`custom_components/epson_ef/coordinator.py:194`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/api.py:285`|

## 5. 环境矩阵

|环境|平台与外部依赖|验证范围与边界|证据|
|-|-|-|-|
|离线测试|CI Python 3.13；开发依赖，无 HA|伪会话、生产类接口替身、真实回环 HTTP；不连接用户设备|`.github/workflows/tests.yml:15`、`.github/workflows/tests.yml:20`、`tests/unit/test_protocol_reference.py:1`|
|最低 HA ST|Python 3.12、HA 2024.12.0、匹配 community fixtures 与 pycares|真实 HA 配置项/状态机/服务/注册表/存储，独立模型充当设备|`requirements-st-min.txt:1`、`tests/system/helpers.py:5`、`tests/system/conftest.py:40`|
|当前基线 HA ST|Python 3.14、pytest-homeassistant 2026.12.2（依赖文件要求 Python≥3.14.2）|两个HA矩阵均将UT/ST隔离执行后合并覆盖率；语句与分支机会合计门禁95%，不是两个单独的95%|`requirements-st-current.txt:1`、`.github/workflows/tests.yml:36`、`.github/workflows/tests.yml:48`、`.coveragerc:2`、`.coveragerc:9`|
|HA 生产目标|实际 HA 宿主、配置项存储与局域网投影仪；最低 HA2024.12.0|宿主安装方式、备份、网络隔离不由本仓库配置；[待确认: 现场完整 HA+设备链路的故障恢复表现]|`hacs.json:3`、`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/api.py:103`|
|人工真机工具|普通 Python 直接连接显式指定地址和端口|diagnose默认只读，显式 --toggle-power 才加入盲切换；verify有HOME/同值设置/电源回环副作用，finally尽力恢复初始电源，不是完整HA+硬件验收|`tools/diagnose_state.py:43`、`tools/diagnose_state.py:49`、`tools/diagnose_state.py:64`、`tools/verify_full.py:55`、`tools/verify_full.py:108`|

矩阵定义执行路径，不表示本轮或远端 CI 已通过。样本只记录 HB71 特定响应与唤醒时间，不能推广为全部固件的保证。证据：`.github/workflows/tests.yml:25`、`tests/fixtures/hb71_readonly_capture.json:1`、`tests/fixtures/hb71_wake_timing.json:1`。

## 6. 容灾与高可用边界

|故障|恢复机制|剩余边界|证据|
|-|-|-|-|
|setup 失败/取消|尝试卸平台；finally 停诊断、关会话、移除上下文，末条目注销服务|协调器构造在后段保护区外；不是注册表迁移/旧实体删除/设备写入的事务回滚，清理自身失败也影响完成程度|`custom_components/epson_ef/__init__.py:129`、`custom_components/epson_ef/__init__.py:305`|
|卸载失败|仅平台卸载成功才关资源，失败保留上下文|没有独立故障切换实例|`custom_components/epson_ef/__init__.py:329`|
|网络不可达|上抛网络异常，协调器交 HA UpdateFailed，后续轮询再探测|旧可选值可能陈旧；无现场 RTO/RPO 数据|`custom_components/epson_ef/api.py:244`、`custom_components/epson_ef/coordinator.py:148`|
|身份迁移冲突/地址换机|已知且读到不同序列号时加载拒绝；重配还拒绝已知序列号但本次不可识别。迁移失败不保存新身份|跨注册表更新无事务回滚；序列号始终不可读时仍有地址别名边界；加载可沿用已保存序列号|`custom_components/epson_ef/__init__.py:97`、`custom_components/epson_ef/__init__.py:111`、`custom_components/epson_ef/__init__.py:129`、`custom_components/epson_ef/config_flow.py:97`|
|对焦中断/未收敛|操作锁、finally OFF、shield 抵御重复取消；停止未确认或最终偏差过大报错|断网时不能证明电机物理停止|`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:803`|
|宿主重启/存储损坏|依赖 HA Store、注册表与 RestoreEntity|备份和可靠性由宿主部署承担，没有集成级副本|`custom_components/epson_ef/__init__.py:37`、`custom_components/epson_ef/number.py:81`|

[待确认: 真机断网、固件持锁、对焦停止与完整 HA+设备重连的现场表现。] 回环故障注入和 ST 是可重复验证入口，不能替代物理故障验收。证据：`tests/unit/test_protocol_reference.py:1`、`tests/system/test_lifecycle.py:1`。

RTO/RPO 没有仓库内现场指标，不填时间目标；身份 Store 与注册表、实体恢复值依赖 HA 持久化和宿主备份，没有本集成定义的副本切换或跨资源原子恢复。证据：`custom_components/epson_ef/__init__.py:92`、`custom_components/epson_ef/__init__.py:129`、`custom_components/epson_ef/number.py:81`。

Gap Backfill 自检：六类模板主题与入口/缓存子节已覆盖，补读权限测试、工具副作用、两套HA依赖和清理/迁移代码；宿主资源、网络策略及现场恢复目标无法由代码确定，已明确边界。本页是作者生成及补读自检，未经A2独立评审，不新增测试执行或远端CI通过声明。
