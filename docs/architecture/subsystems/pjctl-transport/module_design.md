---
project: "ha-epson-ef-projector"
type: module-design
description: "从实际 API 方法和调用点重建协议客户端、响应校验、状态确认、可选读取及对焦清理。公开接口逐签名来自当前 AST，明确工具保留能力、实体曝光和具体入口的失败边界。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块设计：pjctl-transport

## 模块定位与核心职责

EpsonApi 是可脱离 HA 的具体异步设备适配器：提供 HTTP/Digest、响应解释、电源探针、可选读取计划、语义控制和对焦闭环。它不拥有 HA 快照、实体恢复或后台批次调度。证据：`custom_components/epson_ef/api.py:3`、`custom_components/epson_ef/api.py:92`、`custom_components/epson_ef/coordinator.py:222`。

## 内部架构与分层设计

```text
具名设置/按钮、便利读取、对焦闭环
                   ↓
request（id/size/params、Digest、响应结构/错误）
                   ↓
惰性或注入 aiohttp session → HTTP pjctl / 固件 cmdlock
SlowRead + ReadTarget：命令结果 → root/settings/diag patch → 调用方发布
```

|组件|职责|依赖与边界|证据|
|-|-|-|-|
|EpsonApi|连接、认证、语义操作、确认和对焦|aiohttp/asyncio/const；不导入 HA|`custom_components/epson_ef/api.py:8`、`custom_components/epson_ef/api.py:92`|
|ReadTarget / SlowRead|冻结的多目标读取描述|仅数据结构，计划不执行网络|`custom_components/epson_ef/api.py:74`、`custom_components/epson_ef/api.py:473`|
|异常族|基类及不可达、拒绝、超时三个子类|四个类不是互不相干的错误类型|`custom_components/epson_ef/api.py:46`|

当前平台直接调用具体API，没有独立 DDD 领域层、Repository 或数据库接口。证据：`custom_components/epson_ef/button.py:53`、`custom_components/epson_ef/number.py:234`。

## 核心领域模型与状态机

### 对象关系与数据模型

每个 API 持 host/port/URL、session引用及所有权、Digest三元组与nonce-count、focus锁、slow_read_blocked布尔值。ReadTarget 的签名为 `(section: Literal[root,settings,diag], key: str, decoder: Literal[raw,integer,range]=raw)`，SlowRead 为 `(command: str, params: str|None, targets: tuple[ReadTarget,...])`；两者冻结、slots、仅关键词构造。无数据库 ER 关系。证据：`custom_components/epson_ef/api.py:74`、`custom_components/epson_ef/api.py:95`。

### 状态机

|触发/条件|动作|结果及证据|
|-|-|-|
|session缺失或已关闭→请求|创建session并取得所有权|后续close可释放；`custom_components/epson_ef/api.py:119`|
|首次401|解析challenge、计数归零，额外POST一次|再次失败上抛，不无限重试；`custom_components/epson_ef/api.py:237`|
|POST超时/网络错误|清认证缓存并抛分类错误|不构造成功值；`custom_components/epson_ef/api.py:244`|
|产品探活超时|转不可达|产品成功后才清slow_read_blocked；`custom_components/epson_ef/api.py:273`|
|灯时引擎FAIL/超时/断连|FAIL可重查，已处理失败归off|成功但数字无效仍on；其他协议错误传播；`custom_components/epson_ef/api.py:294`|
|单项slow超时/不可达|设置slow_read_blocked，返回空patch|协调器停批；前台产品探活成功清标记；`custom_components/epson_ef/api.py:509`、`custom_components/epson_ef/coordinator.py:228`|
|对焦定位|锁内POS→脉冲→finally OFF→固定暂停→再读|不可读None、容差内返回、耗尽偏差仍大抛错；`custom_components/epson_ef/api.py:777`|

## 关键工作流与算法实现

1. **请求与认证**：size 无参数为0，否则严格 `len(params.split(" "))`；每POST尝试默认10s，401最多额外一次。HTTP200先解析JSON对象、校验非null response类型，再转换resultCode；转换的TypeError/ValueError包装为EpsonApiError，非0为命令失败。证据：`custom_components/epson_ef/api.py:186`、`custom_components/epson_ef/api.py:218`。
2. **快探测与确认**：先产品探活，再灯时每尝试5s；默认仅灯时命令拒绝等1.5s重查。`wait_for_state`默认10s，但每次探测用剩余墙钟预算wait_for包裹，覆盖HTTP/认证重试；HA传45s只约束确认阶段，初始probe、按键、后续刷新在外。未确认时媒体实体刷新后抛错。证据：`custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/const.py:74`。
3. **慢读与服务端阻塞**：按(command,params)去重，唤醒27条替代32个目标读取；FOCUS POS/RANGE、AUTO_FOCUS子索引0/1分别计数。整数/范围解码失败略过目标；超时或不可达置阻塞信号，协调器停止该批。固件cmdlock跨Binder执行，客户端取消不解锁；成功前台产品探活才清信号。8s批预算、游标和发布均归协调器，兼容整包get_settings/get_diagnostics不采用该停批机制。证据：`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/api.py:503`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/coordinator.py:210`。
4. **绝对对焦**：focus锁覆盖完整闭环；最多14次、容差3、脉冲0.1–2s、估计速度65单位/s。每次起动均进入finally，OFF单独任务shield等待，重复取消继续等后传播；OFF失败中止后续脉冲。正常OFF后固定暂停0.45s，不检测两次POS稳定；耗尽后再读，None仍None，超容差抛命令失败，否则返回实测位置。证据：`custom_components/epson_ef/const.py:204`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:777`、`custom_components/epson_ef/api.py:803`。

## 设计模式

|模式/结构|应用与所解决问题|替代方案的边界|证据|
|-|-|-|-|
|具体协议适配器|平台不重复拼固件参数|保留request调试通路，不假装全局安全白名单|`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/api.py:410`|
|不可变读取描述|一条命令服务多个目标，分离计划与调度|不同params不可误合并；不是实体数据库|`custom_components/epson_ef/api.py:473`|
|操作锁与finally清理|绝对对焦互不交错，起动回包丢失也尝试OFF|低层focus方法/raw不自动互斥；auto_focus仅通知期间持锁|`custom_components/epson_ef/api.py:423`、`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`|

## 数据设计

### 存储与持久化

不适用数据库与DDL：会话、认证、锁和阻塞标记均在实例内存；HA快照及恢复存储不在本模块。close仅关闭自身拥有会话并清引用，不清认证或阻塞标记。当前HA装配用EpsonApi(host,port)，工具/测试可注入session。证据：`custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/api.py:113`、`custom_components/epson_ef/__init__.py:274`、`tests/unit/test_protocol_reference.py:241`。

### 缓存策略与数据流

Digest challenge成功后复用，401刷新，POST超时/网络失败清除；没有TTL或API级设备状态缓存。slow_read_blocked是客户端调度信号，不是固件锁的镜像。写操作只返回成功或异常，实体/协调器决定是否提交；API不能保证响应丢失时设备未执行。证据：`custom_components/epson_ef/api.py:106`、`custom_components/epson_ef/api.py:244`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/number.py:234`。

## 接口契约

### 外部固件接口

|接口|请求|成功与失败|证据|
|-|-|-|-|
|POST http://host:port/api/pjctl|JSON id/size/可选params；Digest公共固件参数；默认端口由调用方给8080|HTTP200后检查resultCode；非0抛命令失败，HTTP/结构错误抛API错误|`custom_components/epson_ef/api.py:103`、`custom_components/epson_ef/api.py:186`、`custom_components/epson_ef/const.py:72`|

### 内部公共接口（逐签名）

构造器 `EpsonApi(host: str, port: int, session: aiohttp.ClientSession | None = None)`；API拥有是否释放session的责任，具体见[边界](boundaries.md)。以下44个公开方法来自本轮实际AST，不含构造器/私有方法，签名中async为协程、slow_read_plan为同步方法。证据：`custom_components/epson_ef/api.py:95`。

|签名|返回/失败/语义边界|证据|
|-|-|-|
|`async close() -> None`|只关闭自身拥有的会话，清引用；不清认证或阻塞标记。|`custom_components/epson_ef/api.py:113`|
|`async request(cmd_id: str, params: str \| None=None, timeout: float \| None=None) -> dict[str, Any]`|统一负载、有限401重试及结构校验；API错误上抛；不校验命令白名单。|`custom_components/epson_ef/api.py:173`|
|`async probe_state(verify: bool=True) -> tuple[str, tuple[int, int] \| None]`|产品探活→灯时；on/off及可选灯时；产品超时归不可达，其他协议错误可上抛。|`custom_components/epson_ef/api.py:258`|
|`async wait_for_state(target: str, timeout_s: float=10.0) -> bool`|HTTP/重试纳入剩余总预算；目标确认True，API错误/耗尽False；取消传播。|`custom_components/epson_ef/api.py:318`|
|`async get_product_name() -> str \| None`|产品字符串；API错误/空值None。|`custom_components/epson_ef/api.py:336`|
|`async get_serial_number() -> str \| None`|SNO子索引1；API错误/空值None。|`custom_components/epson_ef/api.py:343`|
|`async get_standby_mode() -> str \| None`|启动模式原始字符串，失败None；不提供未确认标签。|`custom_components/epson_ef/api.py:358`|
|`async set_standby_mode(value: str) -> None`|保留工具写入口，直接透传；无对应HA实体。|`custom_components/epson_ef/api.py:365`|
|`async send_keyevent(keycode: int) -> None`|int键码转字符串发送；不自动提交快照。|`custom_components/epson_ef/api.py:368`|
|`async get_light_time() -> tuple[int, int \| None]`|直接灯时读取；空响应抛命令失败；数字解析仍可ValueError。|`custom_components/epson_ef/api.py:371`|
|`async get_raw(cmd_id: str, params: str \| None=None, *, timeout: float \| None=None) -> str \| None`|API错误/空值None；timeout覆盖每POST尝试，不是双尝试总预算。|`custom_components/epson_ef/api.py:381`|
|`async get_setting(definition: SettingDefinition) -> str \| None`|具名定义get_command，沿用便利读。|`custom_components/epson_ef/api.py:399`|
|`async set_setting(definition: SettingDefinition, value: str) -> None`|选项值或0/1校验；非法值ValueError，成功编码定义set_command。|`custom_components/epson_ef/api.py:403`|
|`async press_button(definition: ButtonDefinition) -> None`|按action分派key/auto_focus/zoom/shift；未知动作ValueError。|`custom_components/epson_ef/api.py:410`|
|`async auto_focus() -> None`|同focus锁内发送通知；不等待物理完成。|`custom_components/epson_ef/api.py:423`|
|`async get_settings() -> dict[str, str]`|保留兼容整包读取，不参与协调器的批预算/停批信号。|`custom_components/epson_ef/api.py:428`|
|`slow_read_plan(*, awake: bool=True) -> tuple[SlowRead, ...]`|同步构造(command,params)去重多目标计划；awake27/off1。|`custom_components/epson_ef/api.py:473`|
|`async read_slow_state(read: SlowRead, *, timeout: float) -> dict[str, Any]`|单项返回patch；超时/不可达置阻塞标记并空patch，其他API错误仅空patch。|`custom_components/epson_ef/api.py:503`|
|`async get_diagnostics() -> dict[str, str]`|保留兼容整包诊断，不是协调器后台执行器。|`custom_components/epson_ef/api.py:534`|
|`async get_distance_mm() -> float \| None`|首token转float；API失败/ValueError/IndexError为None，未做有限值检查。|`custom_components/epson_ef/api.py:547`|
|`async get_light_output() -> int \| None`|子索引0，首token转float再int；捕获ValueError/IndexError，未捕获OverflowError。|`custom_components/epson_ef/api.py:560`|
|`async set_light_output(value: int) -> None`|int编码；未在此强校验50–100或步长。|`custom_components/epson_ef/api.py:570`|
|`async get_picture_preference() -> str \| None`|便利读取投影偏好原始字符串。|`custom_components/epson_ef/api.py:574`|
|`async set_picture_preference(value: str) -> None`|直接传字符串；常规实体优先set_setting的声明值域校验。|`custom_components/epson_ef/api.py:578`|
|`async set_ambient_light(kind: int, on: bool) -> None`|kind3带固定48，其他kind编码开关；不维护恢复状态。|`custom_components/epson_ef/api.py:581`|
|`async set_ambient_brightness(ui_percent: int) -> None`|百分比乘2.55、round后限幅0–255；不构成通用有限值校验。|`custom_components/epson_ef/api.py:594`|
|`async set_ambient_mode(mode_id: int) -> None`|int编码槽位；本方法不拒绝11，实体目录只列3–6。|`custom_components/epson_ef/api.py:604`|
|`async set_test_pattern(on: bool) -> None`|仅选择AGPATTERN 01/00常量；不暴露通用工厂写封装。|`custom_components/epson_ef/api.py:613`|
|`async get_color_gain() -> tuple[int, int, int] \| None`|恰好三个可解析整数；否则None；不检查0–255范围。|`custom_components/epson_ef/api.py:624`|
|`async set_color_gain(r: int, g: int, b: int) -> None`|int编码完整RGB；不检查0–255，缓存读改写锁归协调器。|`custom_components/epson_ef/api.py:641`|
|`async get_refresh_timer() -> int \| None`|首token整数小时，失败/解析错误None。|`custom_components/epson_ef/api.py:656`|
|`async set_refresh_timer(hours: int) -> None`|固定0前缀编码，避开立即刷新变体1；不校验小时范围。|`custom_components/epson_ef/api.py:671`|
|`async get_focus_range() -> tuple[int, int] \| None`|RANGE恰好两个整数，否则None。|`custom_components/epson_ef/api.py:679`|
|`async get_focus_position() -> int \| None`|POS首token整数，失败/解析错误None。|`custom_components/epson_ef/api.py:695`|
|`async focus_step(direction: int) -> None`|方向非负INC、负DEC；低层入口不加focus锁。|`custom_components/epson_ef/api.py:705`|
|`async focus_move_start(direction: int) -> None`|方向非负MAX、负MIN；调用方必须配对停止；不加锁。|`custom_components/epson_ef/api.py:720`|
|`async focus_move_stop() -> None`|发送OFF，可重复；低层方法不加锁。|`custom_components/epson_ef/api.py:731`|
|`async goto_focus(target: int) -> int \| None`|完整锁内闭环；容差内实测值/不可读None；停止失败或耗尽仍偏离抛命令失败。|`custom_components/epson_ef/api.py:735`|
|`async geometry_zoom(direction: int) -> None`|符号映射±104；不发送调整模式进入命令。|`custom_components/epson_ef/api.py:813`|
|`async geometry_shift(dx: int, dy: int) -> None`|dx/dy乘13编码位移；不维护几何缓存。|`custom_components/epson_ef/api.py:823`|
|`async geometry_reset() -> None`|保留重置全部校正工具能力，HA按钮目录不曝光。|`custom_components/epson_ef/api.py:833`|
|`async set_auto_contrast(on: bool) -> None`|保留工具写能力，效果未确认且无HA实体；不同于dynamic_contrast。|`custom_components/epson_ef/api.py:847`|
|`async get_auto_focus_state() -> str \| None`|子索引0便利读，不发送无参数挂起变体。|`custom_components/epson_ef/api.py:858`|
|`async get_auto_focus_target() -> int \| None`|子索引1首token整数，失败/解析错误None。|`custom_components/epson_ef/api.py:866`|

### 配置接口

|配置|类型/默认值|实际范围及责任|证据|
|-|-|-|-|
|host/port/session|str/int/可选session，无地址默认值|调用方提供；未提供/已关闭session则惰性自建|`custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/api.py:119`|
|request.timeout / get_raw.timeout|float或None；每POST默认10s|不覆盖整个401双尝试或闭环总时长|`custom_components/epson_ef/api.py:186`、`custom_components/epson_ef/api.py:381`|
|wait_for_state.timeout_s|float，API默认10s|HA显式45s，仅确认阶段；API错误可提前False|`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:161`|
|slow_read_plan.awake|bool，True|True完整计划，False仅启动模式；批预算由协调器管理|`custom_components/epson_ef/api.py:473`|
|语义范围|const具名选项与数值参数|set_setting强校验选项；其他保留写方法不统一强校验UI范围|`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/api.py:570`、`custom_components/epson_ef/api.py:641`|

### 错误码与异常定义

|类型|触发与边界|调用方语义|证据|
|-|-|-|-|
|EpsonApiError|HTTP错误、JSON/对象/response类型、resultCode转换的TypeError/ValueError等|便利读可None；底层调用上抛|`custom_components/epson_ef/api.py:218`|
|EpsonApiUnavailable|aiohttp.ClientError；产品探活超时也转此类|产品探活不可达，不等于所有引擎读失败|`custom_components/epson_ef/api.py:247`、`custom_components/epson_ef/api.py:277`|
|EpsonApiCommandFailed|resultCode非0、空直接灯时、OFF失败、对焦耗尽未收敛|命令/操作失败；已处理灯时拒绝可归off|`custom_components/epson_ef/api.py:232`、`custom_components/epson_ef/api.py:375`、`custom_components/epson_ef/api.py:800`|
|EpsonApiTimeout|POST尝试超时|清认证；slow读置阻塞信号；确认循环False|`custom_components/epson_ef/api.py:244`、`custom_components/epson_ef/api.py:509`|
|ValueError / 其他原生异常|get_light_time数字解析、声明非法值、resultCode及部分读数的非有限数转int|不是所有失败都包装为API错误，需按具体入口处理|`custom_components/epson_ef/api.py:377`、`custom_components/epson_ef/api.py:406`、`custom_components/epson_ef/api.py:566`|
|CancelledError|调用者取消；对焦先等OFF清理|传播取消，不作为成功/None|`custom_components/epson_ef/api.py:754`|

## 开发指南

### 洞察

读取必须按入口说明：get_raw等便利读降级，request/get_light_time保留异常；结构包装不等于所有数值解码均包装。证据：`custom_components/epson_ef/api.py:228`、`custom_components/epson_ef/api.py:371`、`custom_components/epson_ef/api.py:381`。

### 扩展指南

新增能力先读const实测注释，再补语义方法/具名目录；可选查询加入统一计划并核对子索引，不另造HA调度。危险typed变体不实现：立即刷新关机、氛围kind255、ESCVP工厂写；但底层request及部分保留typed方法仍可绕过实体曝光限制，set_ambient_mode不拒绝11。证据：`custom_components/epson_ef/const.py:98`、`custom_components/epson_ef/const.py:228`、`custom_components/epson_ef/api.py:604`、`custom_components/epson_ef/api.py:671`。

### 风格与约定

保持零HA导入、token-count编码、具名字段访问；设备状态发布留给调用方。保留被实测推翻的注释与更正，不重新用固定±10假设替代闭环。证据：`custom_components/epson_ef/api.py:3`、`custom_components/epson_ef/api.py:196`、`custom_components/epson_ef/const.py:189`。

### 设计哲学

语义操作集中编码，调度与发布分开；保护完整操作而非以单HTTP锁冒充设备事务。成功响应不等于物理完成、可见效果或请求幂等性。证据：`custom_components/epson_ef/api.py:423`、`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:847`。

### 修改检查清单

- [ ] 核对请求结构、size、重试边界和便利读/直接读区别；相关协议模型断言在 `tests/unit/test_protocol_reference.py:188`。
- [ ] 核对慢读去重、停批及探活重开；消费路径为 `custom_components/epson_ef/coordinator.py:210`。
- [ ] 核对OFF失败、重复取消及未收敛；当前算法为 `custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:803`。
- [ ] 保留生成未独立验证状态；测试与真机结果以实际执行记录为准，不把已有测试源码当通过结果。
