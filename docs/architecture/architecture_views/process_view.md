---
project: "ha-epson-ef-projector"
type: view
description: "描述 HA 配置项内的请求协作、后台诊断、实体发布与资源清理。说明确认预算、固件命令锁、操作锁和字段修订的不同边界，以及失败后的刷新、停止和状态结转。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 进程视图（跨单元运行时协作）

运行时协作位于 HA 配置项、协调器协程、实体动作与协议客户端之间；每配置项创建一个 API 和一个协调器。诊断和对焦 OFF 清理显式创建 asyncio 任务，生产集成未建立独立进程、线程池或持久消息代理。证据：`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/coordinator.py:202`、`custom_components/epson_ef/api.py:760`。

## 1. 跨单元协作流程总览

|流程 ID|流程名称|涉及单元|协作模式|一致性级别与边界|详情章节|
|-|-|-|-|-|-|
|GP-001|装配投影仪与平台|entry-core、API、协调器、实体平台|逐步 await；首刷可启动后台任务|快状态先可用，可选字段后补；注册表操作非事务|§5.1；`custom_components/epson_ef/__init__.py:276`|
|GP-002|刷新健康与可选诊断|协调器、API、实体监听者|快轮 await 探针；慢读独立顺序任务|字段版本合并、失败结转；超时停批等前台探活|§3、§5.1；`custom_components/epson_ef/coordinator.py:148`|
|GP-003|修改可读设置及 RGB|实体、API、协调器|await 写成功后同步发布；RGB 锁内整组读改写|本地字段版本保护，不是设备事务|§4、§5.2；`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/coordinator.py:135`|
|GP-004|开关机及静音|媒体播放器、API、协调器|电源、静音分别持操作锁|电源确认失败刷新后抛错；静音仅本地推断|§4、§5.2；`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:203`|
|GP-005|绝对对焦及停止|number、API、设备电机|focus 锁内闭环；独立 OFF 清理任务|容差内返回、不可读 None、耗尽未收敛抛错|§5.3；`custom_components/epson_ef/api.py:735`|
|GP-006|不可读控制与恢复|氛围/图案实体、HA 恢复设施、API|恢复本地属性；成功写入后更新|假定状态，无外部控制校准保证|§4；`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/number.py:322`|
|GP-007|原始服务与响应事件|HA 服务、API、事件总线|await 原始请求，再 async_fire|无持久投递、语义锁及共享快照提交|§3；`custom_components/epson_ef/services.py:64`|
|GP-008|失败清理及卸载|装配根、平台、协调器、API|先回收诊断，再关闭会话|setup 异常/取消清理；正常卸载先要求平台成功|§5.1；`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:329`|

## 2. 同步调用拓扑

“同步调用”指调用方 await 结果，网络 I/O 仍为异步。客户端未设置全局 HTTP 请求锁，实体、快探测与后台诊断可交错；固件 WebApiSrv 的 `synchronized(cmdlock)` 却覆盖 Binder 调用。客户端取消或超时不能使该服务端调用自动结束，因此任务拆分不保证设备快请求免受慢请求阻塞。证据：`custom_components/epson_ef/api.py:205`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/const.py:377`。

```text
配置流 / 配置项装配 ──await 身份和探测──> API ──HTTP POST──> 固件 cmdlock / Binder
HA 快刷新 ──await──> coordinator ──await probe_state──> API
实体动作 ──await 语义操作──> API ──成功──> coordinator 同步提交 / 通知
管理员服务 ──await 原始命令──> API ──结果或捕获错误──> HA 响应事件
```

调用落点：`custom_components/epson_ef/config_flow.py:42`、`custom_components/epson_ef/__init__.py:277`、`custom_components/epson_ef/coordinator.py:153`、`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/services.py:72`。

|调用方→被调用方|协议/机制|超时与重试|降级/失败处理|证据|
|-|-|-|-|-|
|API→固件|Digest HTTP POST JSON|每 POST 尝试默认 10s；首次 401 刷新挑战并额外尝试一次；无通用网络重试|坏 JSON、非对象、非 null 且非字符串 response、resultCode 转换的 TypeError/ValueError 包装为 EpsonApiError（不包含全部原生异常）；非零结果为命令失败；超时/网络错误清认证缓存|`custom_components/epson_ef/api.py:186`、`custom_components/epson_ef/api.py:218`、`custom_components/epson_ef/api.py:244`|
|快探测→API|产品名探活后读灯时|产品名默认每尝试 10s，灯时每尝试 5s；默认仅灯时命令拒绝时等 1.5s 重查一次|产品探活超时归不可达；灯时已处理的超时/断连/FAIL 归 off；成功但数字无效仍 on；其他协议错误不统一解释成待机|`custom_components/epson_ef/api.py:273`、`custom_components/epson_ef/api.py:294`|
|诊断任务→API|去重计划逐项读|8s 批预算；每 POST 尝试传 2s；正常读后暂停 0.2s|命令/解析失败为空 patch；超时或不可达置 slow_read_blocked 并立即停批，成功前台产品探活后恢复|`custom_components/epson_ef/const.py:380`、`custom_components/epson_ef/api.py:503`、`custom_components/epson_ef/coordinator.py:225`|
|电源确认→API|wait_for_state 循环探测|API 参数默认 10s；HA 明确传 45s。每次 probe_state(verify=False) 用剩余预算包裹，含 HTTP 与重试|API 错误或预算耗尽返回 False；媒体实体记警告、请求刷新，然后抛 HomeAssistantError|`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/media_player.py:159`|

45s 仅是 `wait_for_state` 确认阶段的总预算。电源动作此前的新探测、按键发送，以及此后的协调器刷新都在其外；普通 `probe_state` 也没有相同的整轮总预算。因此不能称开关机动作整体硬 45s。证据：`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/media_player.py:186`、`custom_components/epson_ef/api.py:324`。

## 3. 异步消息/事件拓扑

### 3.1 拓扑与清单

```text
快刷新 ──create_task──> 可选诊断 ──合并 data / 通知──> 实体监听者
实体写成功 ──async_commit_state──> 复制快照 / 字段版本 / 通知──> 同源实体
raw_request ──async_fire epson_ef_response──> HA 总线监听者
focus finally ──create_task + shield──> OFF 请求 ──完成后──> 传播取消或返回
```

任务与通知依据：`custom_components/epson_ef/coordinator.py:114`、`custom_components/epson_ef/coordinator.py:202`、`custom_components/epson_ef/services.py:75`、`custom_components/epson_ef/api.py:760`。

|通道/任务|并发及缓冲|生产者→消费者|保障与边界|
|-|-|-|-|
|协调器监听通知|当前快照，无本集成定义的历史队列|成功提交/诊断→实体监听者|commit 的版本登记、复制发布、通知之间无 await；不等于持久消息确认。`custom_components/epson_ef/coordinator.py:93`|
|后台诊断|当前任务指针及未完成任务集合|快刷新→诊断执行器|指针未清前不重复启动；换代取消旧任务，发布前检查 generation；关闭时 gather。`custom_components/epson_ef/coordinator.py:173`、`custom_components/epson_ef/coordinator.py:248`|
|epson_ef_response|HA 总线，集成不保存或重发|raw_request→外部监听者|解析到 API 后，请求返回或捕获 Exception 才发事件；目标解析失败和取消不保证发事件。`custom_components/epson_ef/services.py:64`|
|对焦 OFF 任务|每次运动清理创建一个任务|goto_focus finally→focus_move_stop|shield 等待，重复取消继续等清理结束，再传播取消；无持久恢复队列。`custom_components/epson_ef/api.py:754`|

### 3.2 事件与快照契约

`raw_request` 的响应事件名为 `epson_ef_response`，载荷包含原始目标 `entity_id`、命令 `id`、协议响应字典 `response`；捕获的请求错误改为 `{"error": "异常文本"}`。没有 request_id、事件版本或 trace_id；省略目标时字段为 null。注册 schema 仅接受字符串目标，内部仍兼容列表取首项。证据：`custom_components/epson_ef/services.py:65`、`custom_components/epson_ef/services.py:75`、`custom_components/epson_ef/services.py:97`。

```json
{"entity_id": "media_player.example", "id": "CONFIG_GET_PRODUCT_NAME", "response": {}}
```

协调器快照为内存字典：根含电源、产品、启动模式、灯时及测量时间，`settings` 和 `diag` 为分区。一个 `SlowRead(command, params)` 持多个 `ReadTarget(section, key, decoder)`，将同一次读取投影到多个字段；唤醒计划 27 条，待机仅启动模式一条。证据：`custom_components/epson_ef/api.py:74`、`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/coordinator.py:161`。

### 3.3 投递语义与保障

|保证维度|当前实现及限制|证据|
|-|-|-|
|持久投递|服务调用 async_fire，无存储、ACK、重放或集成级重发；不能承诺至少一次或恰好一次消费|`custom_components/epson_ef/services.py:75`|
|顺序|单诊断任务内顺序 await；客户端无跨快轮、实体和服务的统一 HTTP 序列；固件 cmdlock 也不提供本地业务操作事务|`custom_components/epson_ef/coordinator.py:216`、`custom_components/epson_ef/api.py:285`|
|旧结果隔离|换代后的诊断结果被拒绝；同代读取按开始 revision 过滤本地较新提交字段|`custom_components/epson_ef/coordinator.py:230`、`custom_components/epson_ef/coordinator.py:61`|
|失败续读|游标在 await 前推进；空 patch 不替换旧值；单项超时/不可达停批；批总预算耗尽保留 remaining 供后续快轮续读|`custom_components/epson_ef/coordinator.py:218`、`custom_components/epson_ef/coordinator.py:236`、`custom_components/epson_ef/coordinator.py:242`|
|阻塞后恢复|read_slow_state 设置阻塞标记；probe_state 产品探活成功清标记，再由快刷新调度待补计划；等待超时不是固件解锁证据|`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:509`|

## 4. 一致性策略

### 4.1 策略决策表

|场景|策略与实际保证|适用流程及证据|
|-|-|-|
|可回读写入|写成功后同步 commit：复制快照、记字段版本、通知；不改变在线健康及轮询计时|GP-003；`custom_components/epson_ef/coordinator.py:86`|
|读写竞争|快轮/诊断开始记 revision；返回时拒绝读取开始后的同字段本地提交被旧值覆盖；后续新读仍可校准|GP-002/003；`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:149`、`custom_components/epson_ef/coordinator.py:203`|
|失败/待机字段|不清空旧可选值；待机计划缩减；没有逐字段 TTL，最后已知值不等于当前读数|GP-002；`custom_components/epson_ef/api.py:487`、`custom_components/epson_ef/api.py:509`、`custom_components/epson_ef/coordinator.py:65`|
|可读值恢复|async_restore_setting 只补缺失键；亮度/定时器调用处仅 float 转换，未统一校验有限性、范围或步长|GP-003；`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:143`|
|不可读值恢复|氛围/图案开关仅接受 on/off，光效仅接受现有选项，氛围亮度仅 float 转换；无通用恢复校验器|GP-006；`custom_components/epson_ef/switch.py:129`、`custom_components/epson_ef/switch.py:175`、`custom_components/epson_ef/select.py:117`、`custom_components/epson_ef/number.py:325`|
|不可读写入|氛围/图案标 assumed_state，写成功才更新；媒体静音只恢复布尔属性、默认 False，媒体实体未整体标 assumed_state|GP-004/006；`custom_components/epson_ef/switch.py:132`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/media_player.py:43`、`custom_components/epson_ef/media_player.py:68`|
|并发互斥|四把操作锁分别归媒体电源、媒体静音、协调器 RGB、API focus；无跨这些操作的统一互斥|GP-003/004/005；`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/coordinator.py:137`、`custom_components/epson_ef/api.py:751`|
|RGB 与对焦|RGB 锁覆盖缓存整组读改写及提交，无当前三值则拒写；focus 锁覆盖闭环，auto_focus 仅发通知期间持同一锁|GP-003/005；`custom_components/epson_ef/coordinator.py:135`、`custom_components/epson_ef/api.py:423`、`custom_components/epson_ef/api.py:735`|
|幂等边界|电源先探测，静音先比较本地状态；无请求幂等键或设备事务，响应丢失不能证明设备未写入|GP-004/005；`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/media_player.py:203`、`custom_components/epson_ef/api.py:757`|
|原始旁路|服务直接 request/send_keyevent，绕过操作锁及共享快照提交；无固件命令白名单|GP-007；`custom_components/epson_ef/services.py:51`、`custom_components/epson_ef/services.py:64`|
|认证计数|nonce-count 在无 await 的方法中自增，避免相同客户端协程复用计数；不负责命令互斥|全部网络流程；`custom_components/epson_ef/api.py:145`|

### 4.2 安全清理与补偿边界

没有跨资源原子事务或 Saga。身份迁移逐项修改实体及设备注册表，再保存身份；某条更新冲突时记录失败，但不回滚此前成功条目。setup 资源清理不会撤销身份存储、已迁移注册表或已清理遗留实体。证据：`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:129`、`custom_components/epson_ef/__init__.py:291`、`custom_components/epson_ef/__init__.py:305`。

setup有两段BaseException保护区：产品/身份阶段与首刷新后的平台/服务/监听器阶段。协调器构造位于两者之间、在后段try之外；因此资源回收不覆盖任意构造异常，清理自身失败也不能保证完整回收。证据：`custom_components/epson_ef/__init__.py:276`、`custom_components/epson_ef/__init__.py:289`、`custom_components/epson_ef/__init__.py:305`。

|正向操作|失败/取消后的处理|补偿边界|证据|
|-|-|-|-|
|电源盲切换|确认失败记警告，刷新快照，再抛 HA 错误|不发反向电源键回滚；刷新在确认预算外|`custom_components/epson_ef/media_player.py:159`|
|对焦 MIN/MAX|finally 创建并 shield 等待 OFF；停止失败中止后续脉冲，取消清理后传播|停止是安全清理，无法回滚已移动位置；断网时不能证明物理停止|`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:792`|
|setup 首次探测/身份失败|捕获 BaseException，关闭 API 并重新抛出|涵盖取消；不等于注册表事务撤销|`custom_components/epson_ef/__init__.py:276`|
|setup 首刷/平台等后续失败|若已存入条目则尝试卸载平台；finally 关闭协调器、API，移除运行时条目，最后一项时注销服务|异常与取消均进入路径；嵌套 finally 保护清理顺序|`custom_components/epson_ef/__init__.py:305`|

## 5. 端到端核心时序

### 5.1 装配、刷新、后台诊断与卸载

**触发条件**：HA 加载、刷新或卸载配置项。**参与单元**：entry-core、API、协调器、实体平台。**协调方**：装配根及协调器；逐步发布，不是跨注册表事务。证据：`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/coordinator.py:148`。

```text
装配 → 新 API → await 产品 → 身份核对/迁移 → 新协调器
     → 清理遗留实体 → 种 product → await 首次快刷新
     → 存运行时条目 → await 七平台装配 → 服务注册 / 卸载监听
快刷新 → 记 revision → await 产品探活（成功清 slow_read_blocked）→ await 灯时
       ├─ 不可达：换代取消诊断，抛 UpdateFailed
       └─ 可达：识别实际电源变化/重连 → 换代并使诊断 due
                → 到期且无当前任务时 create_task → 合并快照返回
诊断 → 推进游标/remaining → await 单项
     ├─ 超时/断连：置 blocked → 停批 → 等后续成功前台探活后再调度
     ├─ 命令/解析失败：空 patch，保留旧字段
     └─ 有 patch：校验代际/停止标志 → 按 revision 合并 → 通知 → 暂停
     整批 8s 耗尽：保留剩余游标，下次快轮续读
卸载 → await 平台卸载
     ├─ 失败：返回 False，保留运行时资源
     └─ 成功：移除条目 → await 诊断 shutdown/gather → await API close
              → 最后一项时注销服务
```

证据：`custom_components/epson_ef/__init__.py:276`、`custom_components/epson_ef/__init__.py:329`、`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/coordinator.py:248`。setup 失败/取消走 §4.2 清理分支；正常卸载与 setup 失败处理不是同一个条件路径。

实际电源观察 `_observed_state` 独立于 UI 乐观 `data.state`；电源变化或重连立即令诊断到期，每第 12 个快轮也置 due，成功 settings/diag 提交同样置 due。旧代任务保留在集合直到结束，关闭时会取消并等待。证据：`custom_components/epson_ef/coordinator.py:105`、`custom_components/epson_ef/coordinator.py:166`、`custom_components/epson_ef/coordinator.py:184`、`custom_components/epson_ef/coordinator.py:248`。

### 5.2 写入发布、旧读竞争与电源确认

**触发条件**：实体设置值或执行电源动作。**参与单元**：实体、API、协调器及设备。**一致性策略**：成功写入后按字段发布；电源另有同实体操作锁与有限确认。证据：`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/media_player.py:174`。

```text
旧快轮/诊断：记录 revision=R → await 读取 ……………………… → 返回旧字段
实体写入：                     await 写成功 → revision=R+1 → commit + 通知
旧结果合并：同字段版本>R则保留新提交；其他字段接受，后续新读仍可校准

电源动作：取 power 锁 → await 新探测 → 已达目标则返回
          → await 电源键 → 乐观提交目标 → wait_for_state(target, 45s)
          ├─ 剩余预算内确认：await 协调器刷新 → 返回
          └─ API 错误/预算耗尽：警告 → await 协调器刷新 → 抛 HA 错误
```

证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/api.py:318`。确认阶段的 HTTP 和认证重试受剩余预算约束；初始探测、按键及后续刷新不在其中。刷新自身异常也会向上传播，不能承诺每个失败最终都得到同一文案。

通用开关仅 commit；通用选择器和可读 number 还 await 刷新。RGB 在协调器锁内完成整组三值读改写并 commit；原始服务均不进入这条提交路径。证据：`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/number.py:106`、`custom_components/epson_ef/coordinator.py:135`、`custom_components/epson_ef/services.py:64`。

### 5.3 对焦闭环、未收敛与取消

**触发条件**：number 设置绝对对焦位置。**参与单元**：实体、API、设备电机。**一致性策略**：同 API focus 锁覆盖闭环，返回实测位置才提交；失败不写入目标假值。证据：`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/api.py:735`。

```text
取 focus 锁 → 读 POS
  ├─ 不可读：返回 None → 实体抛 HA 错误，不提交
  ├─ 误差在容差内：返回实测位置 → 实体 commit 后刷新
  └─ 计算限幅脉冲 → try MIN/MAX → sleep
                     finally 独立 OFF 任务 + shield 等待
       ├─ 原流程异常/取消：完成清理后传播，不伪装定位成功
       ├─ OFF 失败：抛命令失败，中止后续脉冲
       └─ 正常停止：固定暂停 0.45s → 下一轮 POS
  尝试耗尽后再读 POS：None 返回 None；偏差超容差抛命令失败；容差内返回实测值
```

证据：`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:777`、`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/number.py:234`。OFF 清理抵御重复取消，但没有“两次 POS 相等才停稳”的实现；单个网络请求超时不等于整段对焦操作总预算。自动对焦仅锁内发送通知，不等待物理运动完成；低层 focus_step/start/stop 和 raw 仍可绕过闭环锁。证据：`custom_components/epson_ef/api.py:423`、`custom_components/epson_ef/api.py:705`、`custom_components/epson_ef/api.py:802`。

## 6. 横切上下文传播

|横切关注点|传播方式与边界|证据|
|-|-|-|
|设备归属|配置项运行时保存 API/coordinator/base_id；原始服务经实体注册表定位条目，省略目标选择首个加载项|`custom_components/epson_ef/__init__.py:294`、`custom_components/epson_ef/services.py:23`|
|身份持久化|序列号校验并迁移稳定前缀，HA Store 保存身份；无注册表与存储的联合原子事务|`custom_components/epson_ef/__init__.py:81`、`custom_components/epson_ef/__init__.py:129`|
|授权|原始服务用 admin 包装器；代码注明无 user_id 的自动化/脚本按 HA 语义放行；schema 不限制固件命令集合|`custom_components/epson_ef/services.py:15`、`custom_components/epson_ef/services.py:80`|
|认证|API 持有 Digest challenge/计数，使用固件内置公共凭据；不传播 HA 用户凭据|`custom_components/epson_ef/api.py:106`、`custom_components/epson_ef/api.py:145`、`custom_components/epson_ef/const.py:79`|
|观测|记录诊断批预算/异常、电源未确认和 OFF 失败；响应事件无统一 trace_id 或请求匹配键|`custom_components/epson_ef/coordinator.py:236`、`custom_components/epson_ef/media_player.py:164`、`custom_components/epson_ef/api.py:770`、`custom_components/epson_ef/services.py:75`|

## 7. 生成自检与剩余验证边界

- Gap Backfill 已按模板补读同步调用、异步任务/事件、投递保障、一致性/清理、三组核心时序及横切上下文；未将进程内通知套写成消息代理保障。任务/事件落点为 `custom_components/epson_ef/coordinator.py:202`、`custom_components/epson_ef/services.py:75`。
- 已区分客户端预算与固件 cmdlock、45s 确认与动作整体、成功发布与物理确认、资源清理与注册表回滚；依据 `custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/__init__.py:305`。
- 本页是上述提交的重新生成产物；沿用用户先前跳过独立评审的决定，仍未经独立验证。测试与真机结果以实际记录为准，不把源码核对当运行结果。
- [待确认: 故障网络下 OFF 实际物理停止情况，以及固件 Binder 长时间占锁时的端到端恢复时间。] 代码只提供尽力停止和前台探活后恢复可选读，不能导出容量、P95 或 SLA：`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/const.py:377`。
