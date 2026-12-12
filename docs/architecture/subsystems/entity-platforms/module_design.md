---
project: ha-epson-ef-projector
type: module-design
description: 七平台与薄公共基类装配35实体，可读快照与不可读本地假定值分属不同所有者。本文逐签名映射78个公共声明，明确确认预算、失败分支和各类恢复校验差异。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块设计：entity-platforms

## 模块定位与核心职责

本模块含entity.py与七个平台，向HA装配35实体：媒体1、传感器2、连通性1、开关10、选择器4、数值7、按钮10。生产装配与35个标识断言相互对应，本文不声明本轮执行结果。证据：`custom_components/epson_ef/__init__.py:25`、`custom_components/epson_ef/switch.py:29`、`custom_components/epson_ef/select.py:25`、`custom_components/epson_ef/number.py:41`、`custom_components/epson_ef/button.py:17`、`tests/unit/test_state_and_entities.py:349`、`tests/system/test_lifecycle.py:31`。

## 内部架构与分层设计

实际模式是HA平台适配与具体API/协调器调用，没有DDD聚合、Repository Port或独立事件总线。EpsonEntity只共享身份/DeviceInfo/默认可用性；平台保留输入规则与恢复。证据：`custom_components/epson_ef/entity.py:13`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/switch.py:126`。

```text
HA平台setup/动作 → 七个平台类 → EpsonEntity → HA CoordinatorEntity
状态property → coordinator快照/本地假定值
可读写动作 → API语义方法 → coordinator.commit → 全部监听者
不可读写动作 → API语义方法 → 本地属性/HA状态
对焦 → API锁内闭环；RGB → coordinator锁内完整读改写
```

图依据：`custom_components/epson_ef/entity.py:22`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/number.py:289`。

|组件|职责/数据来源|依赖及证据|
|-|-|-|
|EpsonEntity|base_id/后缀拼unique_id；DeviceInfo从条目/产品快照构造|HA、协调器；`custom_components/epson_ef/entity.py:22`|
|MediaPlayer|电源、音量/静音、媒体键；根state/附加属性|API、快照、本地静音；`custom_components/epson_ef/media_player.py:39`|
|Sensor/Connectivity|灯时、距离、在线健康|根/diag与last_update_success；`custom_components/epson_ef/sensor.py:53`、`custom_components/epson_ef/sensor.py:86`、`custom_components/epson_ef/binary_sensor.py:46`|
|ConfigSwitch/ConfigSelect|具名设置、选项原值映射|settings与SettingDefinition；`custom_components/epson_ef/switch.py:54`、`custom_components/epson_ef/select.py:42`|
|Number|光源/定时器/对焦/RGB/氛围亮度|快照或本地假定值；`custom_components/epson_ef/number.py:41`|
|Ambient/Pattern|无读通路的本地恢复值、assumed_state|RestoreEntity和API；`custom_components/epson_ef/switch.py:101`、`custom_components/epson_ef/switch.py:154`、`custom_components/epson_ef/select.py:94`|
|Button|具名按键/自动对焦/变焦/位移|ButtonDefinition分派；`custom_components/epson_ef/button.py:17`、`custom_components/epson_ef/button.py:51`|

## 核心领域模型与状态机

### 实体关系（对象引用，非数据库ER）

```text
ConfigEntry + base_id → EpsonEntity → unique_id / DeviceInfo
                         ↓ 持有同一coordinator
coordinator.data {root, settings, diag} ← 可读实体/媒体属性
RestoreEntity历史记录 → 类型各异的校验 → 本地假定值或缺失settings
const具名定义 → 通用设置/按钮/RGB实体的键、选项、动作
```

关系依据：`custom_components/epson_ef/entity.py:22`、`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/select.py:49`。

### 状态机

|状态/触发|进入条件与动作|裁决和结束语义|证据|
|-|-|-|-|
|可读值缺失→已知|快照读取成功，或缺失时接受恢复值|成功写commit；读开始后的本地提交优先于该旧读|`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:118`|
|电源目标请求|锁内新探测；已达目标直接返回；否则按键、目标乐观提交、确认、刷新|确认失败刷新后抛HomeAssistantError；初始探测失败不按盲键|`custom_components/epson_ef/media_player.py:146`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`|
|氛围/图案未知→恢复或写成功|接受本类允许的历史值，或await写成功后本地更新|失败保留旧本地值；始终为假定来源|`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/select.py:114`|
|静音False→布尔恢复→目标值|恢复仅接受bool；锁内目标不同时发切换键|本地值可被遥控器操作偏离；媒体整体未声明assumed_state|`custom_components/epson_ef/media_player.py:43`、`custom_components/epson_ef/media_player.py:68`、`custom_components/epson_ef/media_player.py:203`|
|健康变化|默认实体跟coordinator健康；待机仍可达|按钮/连通性始终available；后者is_on反映健康|`custom_components/epson_ef/entity.py:13`、`custom_components/epson_ef/button.py:47`、`custom_components/epson_ef/binary_sensor.py:41`|

以上为持续HA实体的状态转换，不虚构持久业务终态；一次动作返回或抛错即结束该次调用。证据：`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/select.py:82`。

## 关键工作流与算法实现

1. 可读设置：switch/select交set_setting，成功commit；通用switch不额外刷新，select及可读number会await刷新。RGB由协调器完整提交，不在实体复制读改写。证据：`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/number.py:106`、`custom_components/epson_ef/number.py:289`。
2. 电源：媒体power锁覆盖探测→按需键26→乐观state→确认→刷新。45s仅wait_for_state确认内部预算，初始_probe、_key及随后刷新在外；失败刷新后报错。mute锁另行覆盖本地比较→键164→本地更新。证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:203`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/const.py:74`。
3. 对焦：实体int目标交API锁内MIN/MAX、finally OFF和位置回读；API不可读返回None，停止失败或最终超容差抛EpsonApiCommandFailed。实体只提交成功最终实测位置；不把目标位置当完成值。证据：`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:803`。
4. 无读通路：写成功才更新本地_attr并async_write_ha_state；恢复依HA历史记录，本模块不新建持久化文件。外部控制不会被自动校准。证据：`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/select.py:125`、`custom_components/epson_ef/number.py:339`。

四把操作锁归属是媒体power/mute、API focus、协调器color_gain；raw服务不参加这些序列，也不提交快照。没有全局HTTP互斥。证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/api.py:110`、`custom_components/epson_ef/coordinator.py:51`、`custom_components/epson_ef/services.py:51`、`custom_components/epson_ef/services.py:64`。

## 设计模式

|模式|解决的问题|实际取舍与证据|
|-|-|-|
|薄公共基类|统一身份和DeviceInfo|不吞并平台状态/恢复差异；`custom_components/epson_ef/entity.py:13`|
|具名声明装配|复用键/选项/动作，避免位置解包耦合|特殊能力仍专用类；`custom_components/epson_ef/switch.py:29`、`custom_components/epson_ef/number.py:41`、`custom_components/epson_ef/const.py:17`|
|快照投影与统一提交|属性无需I/O，同源实体收到写后通知|raw旁路，不保证设备外部修改一致性；`custom_components/epson_ef/select.py:71`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/services.py:64`|
|分类型恢复|保留最后已知控制结果|不是所有类型有统一强校验；`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/number.py:322`|

## 数据设计

### 2.1 核心数据模型

|来源/键|平台投影|证据|
|-|-|-|
|root.state/product/standby_mode/light_hours/light_measured_at|媒体电源、DeviceInfo、灯时及附加属性|`custom_components/epson_ef/entity.py:36`、`custom_components/epson_ef/media_player.py:78`、`custom_components/epson_ef/sensor.py:53`|
|settings.<key>|通用switch/select、光源/定时器/对焦；原始字符串保留raw_value|`custom_components/epson_ef/switch.py:73`、`custom_components/epson_ef/select.py:71`、`custom_components/epson_ef/number.py:95`|
|diag.distance_mm/color_gain/focus_range|毫米→米；RGB共享三元组；对焦范围属性|`custom_components/epson_ef/sensor.py:86`、`custom_components/epson_ef/number.py:274`、`custom_components/epson_ef/number.py:219`|
|本地_attr_is_on/current_option/native_value/is_volume_muted|无读通路的最后已知值；静音默认False，其余相关值初始None|`custom_components/epson_ef/switch.py:124`、`custom_components/epson_ef/select.py:112`、`custom_components/epson_ef/number.py:320`、`custom_components/epson_ef/media_player.py:45`|

### 2.2 存储与持久化设计

本模块无关系数据库或独立DDL，持久化由HA RestoreEntity提供；真实HA测试有清空内存缓存后从序列化Store恢复氛围开关/亮度的断言，不等于所有恢复字段或真实宿主重启已覆盖。证据：`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/number.py:322`、`tests/system/test_lifecycle.py:434`。

|恢复对象|实际接受条件|落点/限制|证据|
|-|-|-|-|
|氛围开关|历史state严格on/off|本地is_on；无记录None|`custom_components/epson_ef/switch.py:126`|
|测试图案|历史state严格on/off|本地is_on；无记录None|`custom_components/epson_ef/switch.py:172`|
|氛围模式|历史state属于当前_attr_options|本地current_option；移除选项不恢复|`custom_components/epson_ef/select.py:114`|
|媒体静音|历史属性is_volume_muted是bool|本地静音；其余值保留默认False|`custom_components/epson_ef/media_player.py:68`|
|光源亮度|非unknown/unavailable且可float转换|str(float)→async_restore_setting，仅填缺失；没有finite/范围/步长校验|`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/coordinator.py:118`|
|刷新定时器|非unknown/unavailable且可float转换|同上；不能称恢复保证1–24整数|`custom_components/epson_ef/number.py:143`|
|氛围亮度|非unknown/unavailable且可float转换|直接本地float；没有finite/0–100校验|`custom_components/epson_ef/number.py:322`|

通用switch/select、对焦和RGB未继承RestoreEntity；不应泛化所有设置均恢复。float路径可接受NaN/Infinity/超范围记录的风险见[风险](risk.md)。证据：`custom_components/epson_ef/switch.py:54`、`custom_components/epson_ef/select.py:42`、`custom_components/epson_ef/number.py:184`、`custom_components/epson_ef/number.py:243`、`custom_components/epson_ef/number.py:89`。

### 2.3 缓存策略

可读值只有coordinator快照，不另存实体镜像；恢复仅填缺失，不覆盖实时读。写后是否刷新按平台区分。灯时有measured_at和按data.state派生的stale，距离仅在非on时设置stale；设备仍on但灯时解析失败而沿用旧值时，灯时stale仍可能False。这些标志不是完备新鲜度判据，也没有统一TTL。证据：`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/coordinator.py:161`、`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/sensor.py:57`、`custom_components/epson_ef/sensor.py:96`。

### 数据流图

```text
读：快照 → 同步property → HA状态
可读写：HA输入 → 语义API → 成功commit → 通知同源实体 → 后续读取校准
不可读写：HA输入 → 语义API → 成功本地更新 → HA恢复存储
恢复：HA历史值 → 本类校验 → 缺失快照或本地假定值
```

证据：`custom_components/epson_ef/select.py:71`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/number.py:81`。

## 接口契约

### 外部接口

以下从本模块源AST逐声明提取全部公共方法、构造器、生命周期和property（包括内部传感器基类构造器），不伪造继承但未重写的HA接口。property的括号仅表示Python签名，实际按属性访问；所有setup回调返回None并调用async_add_entities。本表是源码机械核对，非测试执行。证据见每项当前锚点。

|文件/类|当前声明（逐签名）|证据|
|-|-|-|
|entity.EpsonEntity|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str, *, suffix: str \| None=None) -> None`|`custom_components/epson_ef/entity.py:22`|
|entity.EpsonEntity|`def device_info(self) -> DeviceInfo`|`custom_components/epson_ef/entity.py:36`|
|media_player.平台入口|`async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None`|`custom_components/epson_ef/media_player.py:30`|
|media_player.Ef50MediaPlayer|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str) -> None`|`custom_components/epson_ef/media_player.py:57`|
|media_player.Ef50MediaPlayer|`async def async_added_to_hass(self) -> None`|`custom_components/epson_ef/media_player.py:68`|
|media_player.Ef50MediaPlayer|`def state(self) -> MediaPlayerState \| None`|`custom_components/epson_ef/media_player.py:78`|
|media_player.Ef50MediaPlayer|`def extra_state_attributes(self) -> dict[str, Any]`|`custom_components/epson_ef/media_player.py:87`|
|media_player.Ef50MediaPlayer|`async def async_turn_on(self) -> None`|`custom_components/epson_ef/media_player.py:174`|
|media_player.Ef50MediaPlayer|`async def async_turn_off(self) -> None`|`custom_components/epson_ef/media_player.py:186`|
|media_player.Ef50MediaPlayer|`async def async_volume_up(self) -> None`|`custom_components/epson_ef/media_player.py:197`|
|media_player.Ef50MediaPlayer|`async def async_volume_down(self) -> None`|`custom_components/epson_ef/media_player.py:200`|
|media_player.Ef50MediaPlayer|`async def async_mute_volume(self, mute: bool) -> None`|`custom_components/epson_ef/media_player.py:203`|
|media_player.Ef50MediaPlayer|`async def async_media_play(self) -> None`|`custom_components/epson_ef/media_player.py:215`|
|media_player.Ef50MediaPlayer|`async def async_media_pause(self) -> None`|`custom_components/epson_ef/media_player.py:218`|
|media_player.Ef50MediaPlayer|`async def async_media_previous_track(self) -> None`|`custom_components/epson_ef/media_player.py:221`|
|media_player.Ef50MediaPlayer|`async def async_media_next_track(self) -> None`|`custom_components/epson_ef/media_player.py:224`|
|sensor.平台入口|`async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None`|`custom_components/epson_ef/sensor.py:22`|
|sensor._Ef50Sensor|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str) -> None`|`custom_components/epson_ef/sensor.py:37`|
|sensor.Ef50LightHoursSensor|`def native_value(self) -> int \| None`|`custom_components/epson_ef/sensor.py:53`|
|sensor.Ef50LightHoursSensor|`def extra_state_attributes(self) -> dict[str, Any]`|`custom_components/epson_ef/sensor.py:57`|
|sensor.Ef50DistanceSensor|`def native_value(self) -> float \| None`|`custom_components/epson_ef/sensor.py:86`|
|sensor.Ef50DistanceSensor|`def extra_state_attributes(self) -> dict[str, Any]`|`custom_components/epson_ef/sensor.py:96`|
|binary_sensor.平台入口|`async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None`|`custom_components/epson_ef/binary_sensor.py:18`|
|binary_sensor.Ef50ConnectivitySensor|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str) -> None`|`custom_components/epson_ef/binary_sensor.py:35`|
|binary_sensor.Ef50ConnectivitySensor|`def available(self) -> bool`|`custom_components/epson_ef/binary_sensor.py:41`|
|binary_sensor.Ef50ConnectivitySensor|`def is_on(self) -> bool`|`custom_components/epson_ef/binary_sensor.py:46`|
|switch.平台入口|`async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None`|`custom_components/epson_ef/switch.py:29`|
|switch.Ef50ConfigSwitch|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str, definition: SettingDefinition) -> None`|`custom_components/epson_ef/switch.py:59`|
|switch.Ef50ConfigSwitch|`def is_on(self) -> bool \| None`|`custom_components/epson_ef/switch.py:77`|
|switch.Ef50ConfigSwitch|`def extra_state_attributes(self) -> dict[str, Any]`|`custom_components/epson_ef/switch.py:84`|
|switch.Ef50ConfigSwitch|`async def async_turn_on(self, **kwargs: Any) -> None`|`custom_components/epson_ef/switch.py:94`|
|switch.Ef50ConfigSwitch|`async def async_turn_off(self, **kwargs: Any) -> None`|`custom_components/epson_ef/switch.py:97`|
|switch.Ef50AmbientLightSwitch|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str, definition: AmbientSwitchDefinition) -> None`|`custom_components/epson_ef/switch.py:111`|
|switch.Ef50AmbientLightSwitch|`async def async_added_to_hass(self) -> None`|`custom_components/epson_ef/switch.py:126`|
|switch.Ef50AmbientLightSwitch|`def assumed_state(self) -> bool`|`custom_components/epson_ef/switch.py:133`|
|switch.Ef50AmbientLightSwitch|`async def async_turn_on(self, **kwargs: Any) -> None`|`custom_components/epson_ef/switch.py:147`|
|switch.Ef50AmbientLightSwitch|`async def async_turn_off(self, **kwargs: Any) -> None`|`custom_components/epson_ef/switch.py:150`|
|switch.Ef50TestPatternSwitch|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str) -> None`|`custom_components/epson_ef/switch.py:166`|
|switch.Ef50TestPatternSwitch|`async def async_added_to_hass(self) -> None`|`custom_components/epson_ef/switch.py:172`|
|switch.Ef50TestPatternSwitch|`def assumed_state(self) -> bool`|`custom_components/epson_ef/switch.py:179`|
|switch.Ef50TestPatternSwitch|`async def async_turn_on(self, **kwargs: Any) -> None`|`custom_components/epson_ef/switch.py:193`|
|switch.Ef50TestPatternSwitch|`async def async_turn_off(self, **kwargs: Any) -> None`|`custom_components/epson_ef/switch.py:196`|
|select.平台入口|`async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None`|`custom_components/epson_ef/select.py:25`|
|select.Ef50ConfigSelect|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str, definition: SettingDefinition) -> None`|`custom_components/epson_ef/select.py:49`|
|select.Ef50ConfigSelect|`def current_option(self) -> str \| None`|`custom_components/epson_ef/select.py:71`|
|select.Ef50ConfigSelect|`def extra_state_attributes(self) -> dict[str, Any]`|`custom_components/epson_ef/select.py:78`|
|select.Ef50ConfigSelect|`async def async_select_option(self, option: str) -> None`|`custom_components/epson_ef/select.py:82`|
|select.Ef50AmbientModeSelect|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str) -> None`|`custom_components/epson_ef/select.py:105`|
|select.Ef50AmbientModeSelect|`async def async_added_to_hass(self) -> None`|`custom_components/epson_ef/select.py:114`|
|select.Ef50AmbientModeSelect|`def assumed_state(self) -> bool`|`custom_components/epson_ef/select.py:121`|
|select.Ef50AmbientModeSelect|`async def async_select_option(self, option: str) -> None`|`custom_components/epson_ef/select.py:125`|
|number.平台入口|`async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None`|`custom_components/epson_ef/number.py:41`|
|number.Ef50LightOutputNumber|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str) -> None`|`custom_components/epson_ef/number.py:76`|
|number.Ef50LightOutputNumber|`async def async_added_to_hass(self) -> None`|`custom_components/epson_ef/number.py:81`|
|number.Ef50LightOutputNumber|`def native_value(self) -> float \| None`|`custom_components/epson_ef/number.py:96`|
|number.Ef50LightOutputNumber|`async def async_set_native_value(self, value: float) -> None`|`custom_components/epson_ef/number.py:106`|
|number.Ef50LightOutputNumber|`def extra_state_attributes(self) -> dict[str, Any]`|`custom_components/epson_ef/number.py:116`|
|number.Ef50RefreshTimerNumber|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str) -> None`|`custom_components/epson_ef/number.py:138`|
|number.Ef50RefreshTimerNumber|`async def async_added_to_hass(self) -> None`|`custom_components/epson_ef/number.py:143`|
|number.Ef50RefreshTimerNumber|`def native_value(self) -> float \| None`|`custom_components/epson_ef/number.py:158`|
|number.Ef50RefreshTimerNumber|`def extra_state_attributes(self) -> dict[str, Any]`|`custom_components/epson_ef/number.py:168`|
|number.Ef50RefreshTimerNumber|`async def async_set_native_value(self, value: float) -> None`|`custom_components/epson_ef/number.py:174`|
|number.Ef50FocusNumber|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str) -> None`|`custom_components/epson_ef/number.py:201`|
|number.Ef50FocusNumber|`def native_value(self) -> float \| None`|`custom_components/epson_ef/number.py:207`|
|number.Ef50FocusNumber|`def extra_state_attributes(self) -> dict[str, Any]`|`custom_components/epson_ef/number.py:219`|
|number.Ef50FocusNumber|`async def async_set_native_value(self, value: float) -> None`|`custom_components/epson_ef/number.py:226`|
|number.Ef50ColorGainNumber|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str, definition: ColorGainDefinition) -> None`|`custom_components/epson_ef/number.py:261`|
|number.Ef50ColorGainNumber|`def native_value(self) -> float \| None`|`custom_components/epson_ef/number.py:274`|
|number.Ef50ColorGainNumber|`def extra_state_attributes(self) -> dict[str, Any]`|`custom_components/epson_ef/number.py:281`|
|number.Ef50ColorGainNumber|`async def async_set_native_value(self, value: float) -> None`|`custom_components/epson_ef/number.py:289`|
|number.Ef50AmbientBrightnessNumber|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str) -> None`|`custom_components/epson_ef/number.py:314`|
|number.Ef50AmbientBrightnessNumber|`async def async_added_to_hass(self) -> None`|`custom_components/epson_ef/number.py:322`|
|number.Ef50AmbientBrightnessNumber|`def assumed_state(self) -> bool`|`custom_components/epson_ef/number.py:335`|
|number.Ef50AmbientBrightnessNumber|`async def async_set_native_value(self, value: float) -> None`|`custom_components/epson_ef/number.py:339`|
|button.平台入口|`async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None`|`custom_components/epson_ef/button.py:17`|
|button.Ef50Button|`def __init__(self, entry: ConfigEntry, coordinator: Ef50Coordinator, base_id: str, definition: ButtonDefinition) -> None`|`custom_components/epson_ef/button.py:34`|
|button.Ef50Button|`def available(self) -> bool`|`custom_components/epson_ef/button.py:47`|
|button.Ef50Button|`async def async_press(self) -> None`|`custom_components/epson_ef/button.py:51`|

### 内部接口

|调用接口/签名|参数、返回和异常边界|证据|
|-|-|-|
|async_commit_state(*, settings: dict[str,str] \| None=None, diag: dict[str,str] \| None=None, **values: Any) -> None|同步callback，复制发布并通知，不标记在线|`custom_components/epson_ef/coordinator.py:86`|
|async_restore_setting(key: str, value: str) -> None|仅快照键缺失时提交恢复值|`custom_components/epson_ef/coordinator.py:118`|
|async async_set_color_gain_channel(channel: int, value: int) -> None|共享锁内读取快照三元组、改单通道、完整写入/提交；缺失拒写|`custom_components/epson_ef/coordinator.py:135`|
|async set_setting(definition: SettingDefinition, value: str) -> None|目录值域校验；非法值ValueError，写失败API异常|`custom_components/epson_ef/api.py:403`|
|async press_button(definition: ButtonDefinition) -> None|具名动作分派；未知action为ValueError|`custom_components/epson_ef/api.py:410`|
|async goto_focus(target: int) -> int \| None|成功最终实测位置，不可读None，停止失败/不收敛抛API异常|`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:803`|
|async wait_for_state(target: str, timeout_s: float=10.0) -> bool|确认阶段墙钟预算；媒体调用传45，不是整个开关动作时限|`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:159`|

其余平台直接调用set_light_output/set_refresh_timer/set_ambient_*/set_test_pattern/send_keyevent，返回None并上抛API失败；平台不拼wire payload。具体写入锚点：`custom_components/epson_ef/api.py:368`、`custom_components/epson_ef/api.py:570`、`custom_components/epson_ef/api.py:581`、`custom_components/epson_ef/api.py:594`、`custom_components/epson_ef/api.py:604`、`custom_components/epson_ef/api.py:613`、`custom_components/epson_ef/api.py:671`。

### 配置接口

|配置|来源/默认或范围|限制与证据|
|-|-|-|
|name/base_id|entry.data.name或DEFAULT_NAME；base_id由入口传入|实体不自行选择设备身份；`custom_components/epson_ef/entity.py:22`、`custom_components/epson_ef/media_player.py:57`|
|光源/定时器|HA元数据50–100 step5；1–24 step1|平台int转换，无统一本地范围校验；API分别直接编码；`custom_components/epson_ef/number.py:68`、`custom_components/epson_ef/number.py:130`、`custom_components/epson_ef/number.py:106`、`custom_components/epson_ef/number.py:174`、`custom_components/epson_ef/api.py:570`、`custom_components/epson_ef/api.py:671`|
|对焦/RGB|HA元数据0–264 step1；0–255 step1|对焦目标交闭环；RGB交协调器；`custom_components/epson_ef/number.py:194`、`custom_components/epson_ef/number.py:255`、`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/number.py:289`|
|氛围亮度/模式|0–100 step1；4个已声明标签|API把亮度缩放并clamp到0–255；实体成功本地值仍来自输入int，直接绕HA范围调用可能不同；`custom_components/epson_ef/number.py:306`、`custom_components/epson_ef/number.py:339`、`custom_components/epson_ef/select.py:103`、`custom_components/epson_ef/api.py:594`|
|目录键/翻译|Setting/Button等具名定义与translation_key|无独立平台配置流，目录变更须同步三份资源；`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/select.py:49`、`tests/unit/test_const_contract.py:59`|

### 错误码与异常定义

|场景|异常/结果|成功状态是否发布|证据|
|-|-|-|-|
|EpsonApiError写失败|转HomeAssistantError；媒体按不可达/拒绝/其他分类文案|不提交/不翻转|`custom_components/epson_ef/media_player.py:134`、`custom_components/epson_ef/switch.py:87`|
|未知选项|本地HomeAssistantError，不发设备请求|不发布|`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/select.py:125`|
|确认False|警告、刷新、HomeAssistantError|已有乐观state由刷新校准，不把未确认当正常成功|`custom_components/epson_ef/media_player.py:159`|
|对焦None或API未收敛|None转HA错误；未收敛API错误转HA错误|不提交目标/最终失败值|`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/api.py:803`|
|字段缺失/格式错误|大多数数值property返回None；select未知raw原样返回|不补默认零；float并未拒绝非有限值|`custom_components/epson_ef/number.py:95`、`custom_components/epson_ef/select.py:71`|
|非API异常|int/float转换、API目录ValueError不被except EpsonApiError统一转换|不能宣称所有非法参数都有统一HA文案|`custom_components/epson_ef/number.py:106`、`custom_components/epson_ef/api.py:403`|

## 开发指南

### 洞察

状态分共享可读快照、本地不可读假定值、轮询健康三种来源；不要把按钮available、待机、电源确认或恢复值互相等同。证据：`custom_components/epson_ef/entity.py:13`、`custom_components/epson_ef/button.py:47`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/switch.py:133`。

### 扩展指南

常规设置优先扩具名目录并同步稳定键、选项、三份翻译和遗留清理；特殊能力明确是否可回读、初始值、恢复校验及失败处理。不要复制对焦/RGB算法；新增不可读数值不得把仅float转换描述为完整输入校验。证据：`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/__init__.py:179`、`tests/unit/test_const_contract.py:59`、`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/number.py:289`、`custom_components/epson_ef/number.py:322`。

### 风格与约定

property仅投影已有数据；固件wire编码归API，可读成功写统一commit，恢复仅补缺失；具名描述按字段访问，EpsonEntity统一身份。证据：`custom_components/epson_ef/select.py:71`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/entity.py:22`。

### 设计哲学

保留薄共享基类和具体平台差异，用实际状态所有权与完整操作锁约束并发。四锁不包含管理员raw或外部遥控器；当前代码不提供全设备事务。证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/api.py:110`、`custom_components/epson_ef/coordinator.py:51`、`custom_components/epson_ef/services.py:64`。

### 修改检查清单

- [ ] 对照78个当前声明、35实体标识、翻译和具名目录检查接口变化；`tests/unit/test_state_and_entities.py:349`、`tests/unit/test_const_contract.py:59`。
- [ ] 检查写失败不提交、同源通知、仅缺失恢复及各类历史值校验；`tests/unit/test_entity_behaviors.py:51`、`tests/unit/test_entity_behaviors.py:512`、`tests/unit/test_entity_behaviors.py:593`。
- [ ] 检查HA服务/存储序列化路径以及断网物理行为的独立边界；已有真实HA测试不等于本轮执行或全硬件验收；`tests/system/test_lifecycle.py:239`、`tests/system/test_lifecycle.py:434`、`tests/fixtures/pjctl_contract.json:25`。

Gap Backfill：已补齐对象关系、状态分支、存储/缓存、全部公共签名及配置/异常契约；逐类核对RestoreEntity。独立评审沿用用户跳过，本页为作者重生成与机械核对；[待确认: 非有限/越界历史数值在不同HA版本序列化时的具体表现，以及真机故障下物理停止。] 当前缺口证据：`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:322`、`custom_components/epson_ef/api.py:770`。
