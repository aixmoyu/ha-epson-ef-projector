---
project: ha-epson-ef-projector
type: module-design
description: "本模块以 ConfigEntry 为装配单元，管理稳定身份、HA 配置流、支持入口和资源释放。设计明确 setup 两个异常保护区、正常卸载失败保留资源、非事务身份更新，以及管理员 raw 服务和诊断脱敏的实际边界。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块设计：entry-core

## 模块定位与核心职责

负责设备配置、装配、迁移、卸载及服务/诊断适配；固件编码归API，共享状态合并归协调器。证据：`custom_components/epson_ef/__init__.py:14`、`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/config_flow.py:25`、`custom_components/epson_ef/services.py:47`、`custom_components/epson_ef/diagnostics.py:22`。

## 内部架构与分层设计

|组件|职责/依赖|锚点|
|-|-|-|
|入口hook/身份helper|ConfigEntry、Store、registry→API/协调器/七平台|`custom_components/epson_ef/__init__.py:37`、`custom_components/epson_ef/__init__.py:270`|
|Ef50ConfigFlow / Ef50OptionsFlow|voluptuous输入、API探测、身份门控、manager更新/reload|`custom_components/epson_ef/config_flow.py:25`、`custom_components/epson_ef/config_flow.py:145`|
|服务适配器|hass.data/registry定位API，管理员包装器，键/原始请求|`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/services.py:47`|
|诊断hook|读取配置/快照/缓存属性，按键脱敏|`custom_components/epson_ef/diagnostics.py:22`|

```text
HA管理器/流程/支持入口 → 本模块适配与编排
  ├→ Store / ConfigEntry / entity与device registry
  ├→ EpsonApi / Ef50Coordinator / 七平台
  └→ HA管理员服务 / 事件总线 / 脱敏helper
```

依赖方向来自上述导入/调用；无独立领域仓储接口、自管数据库或分布式服务，见 `custom_components/epson_ef/__init__.py:7`、`custom_components/epson_ef/services.py:7`。

## 核心领域模型与状态机

### 实体关系

```text
ConfigEntry(entry_id,data,options,unique_id)
  ├→ Store[epson_ef.<entry_id>.identity]：identity / serial
  ├→ entity/device registry：本项unique_id / identifiers
  └→ hass.data[epson_ef][entry_id]：api / coordinator / product / base_id / serial
       └→ 七平台共享对象
```

身份和连接参数分开；Store的identity起初可固定地址，发现serial后变serial，ConfigEntry.unique_id也会更新。不是永远不修改ConfigEntry。证据：`custom_components/epson_ef/__init__.py:92`、`custom_components/epson_ef/__init__.py:113`、`custom_components/epson_ef/__init__.py:119`、`custom_components/epson_ef/__init__.py:294`。

### 状态机

|触发/条件|动作|终态/分支|证据|
|-|-|-|-|
|user输入，产品非None|读取serial、设置unique_id、去重|创建entry；重复abort；不可达回表单|`custom_components/epson_ef/config_flow.py:41`|
|reconfigure且有已知serial|核对新地址产品和serial|缺失cannot_identify，不同wrong_device；通过后manager更新|`custom_components/epson_ef/config_flow.py:97`|
|setup产品/身份保护区|读产品、base_id|失败/取消close API并重抛|`custom_components/epson_ef/__init__.py:276`|
|setup后段保护区|清退役、种产品、首刷新、存上下文、forward、注册服务/监听|成功True；异常/取消进入资源补偿|`custom_components/epson_ef/__init__.py:290`|
|后段失败且已存上下文|尝试卸平台，再嵌套finally shutdown/close、移除上下文|无其他项时注销服务；非持久化事务回滚|`custom_components/epson_ef/__init__.py:305`|
|正常unload平台返回False|不移除上下文、不停诊断、不关API|返回False保留活资源|`custom_components/epson_ef/__init__.py:329`|
|正常unload成功|pop本项、shutdown、close|剩余项保留服务，末项才注销|`custom_components/epson_ef/__init__.py:331`|

协调器构造在第二保护区外；关闭/卸载自身异常仍按Python传播，不能宣称任意构造或清理故障都能完成全部补偿。两处保护区也不恢复之前的Store、注册表更新或退役删除。证据：`custom_components/epson_ef/__init__.py:289`、`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:113`、`custom_components/epson_ef/__init__.py:266`。

## 关键工作流与算法实现

1. 身份来源：expected优先Store.serial，否则用不含冒号的entry.unique_id；discovered来自设备。setup只有二者都存在且不同才拒绝，读不到新serial时可沿用expected。无serial时复用Store.identity，否则首次固定host:port。证据：`custom_components/epson_ef/__init__.py:94`、`custom_components/epson_ef/__init__.py:119`。
2. 去重与迁移：扫描忽略自身/SOURCE_IGNORE，按host和默认补齐port精确匹配，再按传入serial对比unique_id/Store.serial。有serial时从保存旧identity（可早于多次IP变化）迁移本项实体前缀和设备标识；ValueError记失败但继续其他项，失败不保存新Store身份。已迁移项不回滚；冲突消除后仍以旧前缀扫描剩余项，再保存和更新unique_id。证据：`custom_components/epson_ef/__init__.py:46`、`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:129`、`tests/system/test_identity.py:56`。
3. 配置差异：user允许初次serial缺失并用地址unique_id；reconfigure对已知serial更严格，缺失/不符分别报错。成功manager更新data/unique_id；changed且无update_listeners才显式reload，否则监听器负责；options保存间隔，setup优先options。证据：`custom_components/epson_ef/config_flow.py:51`、`custom_components/epson_ef/config_flow.py:97`、`custom_components/epson_ef/config_flow.py:120`、`custom_components/epson_ef/__init__.py:285`。
4. 历史处理：v1强制port8080、移除enable_camera、版本2，保留其他data；退役实体遍历本项registry，以实体domain和base_id/当前host:port组成的明确unique_id集合删除，不按显示名或全局模糊匹配。历史同名传感器/选择器可先后退役，不等于当前仍创建它们。证据：`custom_components/epson_ef/__init__.py:70`、`custom_components/epson_ef/__init__.py:188`、`custom_components/epson_ef/__init__.py:222`、`custom_components/epson_ef/__init__.py:253`。
5. 资源所有权：产品/身份异常（含取消）关闭API；首刷新到监听注册异常（含取消）走平台/诊断/API/上下文补偿。正常卸载平台False不清理；其他项存在时服务继续可路由。保护区与非事务限制如上。证据：`custom_components/epson_ef/__init__.py:276`、`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:329`、`tests/system/test_lifecycle.py:188`。
6. 支持入口：按已加载entry取API；send_key转换并转发，raw只把request内Exception转error字典后发事件。诊断按键调用HA脱敏helper，不发固件请求、不输出_auth内容，只给nonce缓存bool。证据：`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/services.py:51`、`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/diagnostics.py:26`。

## 设计模式

|方式|解决的问题/取舍|证据|
|-|-|-|
|配置项装配根|七平台共享同一API/协调器，资源集中归属；依赖具体对象|`custom_components/epson_ef/__init__.py:274`、`custom_components/epson_ef/__init__.py:294`|
|稳定身份与地址分离|地址改变仍保留身份；serial可触发非原子registry迁移|`custom_components/epson_ef/__init__.py:81`、`custom_components/epson_ef/__init__.py:129`|
|声明式定向清理|显式平台/后缀表消除本项退役实体，需随演进维护|`custom_components/epson_ef/__init__.py:222`、`custom_components/epson_ef/__init__.py:264`|
|HA服务/诊断适配|复用管理员包装、事件与键名脱敏；授权不等于命令安全|`custom_components/epson_ef/services.py:80`、`custom_components/epson_ef/diagnostics.py:30`|

## 数据设计

### 核心模型与持久化

连接参数/选项归ConfigEntry；identity/serial归版本1 Store；长期设备/实体标识归HA注册表。新serial顺序为registry迁移→Store保存→ConfigEntry.unique_id更新，任何已完成副作用均无跨组件回滚。无本模块数据库DDL。证据：`custom_components/epson_ef/__init__.py:92`、`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:113`。

### 缓存策略

hass.data保存已加载对象，无TTL；成功卸载或受保护setup失败移除本项。coordinator决定读数新鲜度，诊断只读快照/API属性，Store身份不是设备在线状态。证据：`custom_components/epson_ef/__init__.py:294`、`custom_components/epson_ef/__init__.py:316`、`custom_components/epson_ef/__init__.py:332`、`custom_components/epson_ef/diagnostics.py:26`。

## 接口契约

### 公共生命周期、流程与支持接口

以下逐签名核对；hass:HomeAssistant，entry:ConfigEntry，未省略异步/回调差别。

|接口|签名/返回|行为与证据|
|-|-|-|
|async_migrate_entry|async(hass,entry)→bool|v1迁v2；其他版本分支直接True；`custom_components/epson_ef/__init__.py:70`|
|async_setup_entry|async(hass,entry)→bool|成功True；两保护区异常/取消清理重抛；`custom_components/epson_ef/__init__.py:270`|
|async_unload_entry|async(hass,entry)→bool|返回平台结果；False保留资源；`custom_components/epson_ef/__init__.py:329`|
|Ef50ConfigFlow.async_get_options_flow|static callback(config_entry:ConfigEntry)→Ef50OptionsFlow|返回无参options对象；`custom_components/epson_ef/config_flow.py:30`|
|Ef50ConfigFlow.async_step_user|async(self,user_input:dict[str,Any]或None=None)→FlowResult|表单/创建/abort；`custom_components/epson_ef/config_flow.py:37`|
|Ef50ConfigFlow.async_step_reconfigure|async(self,user_input:dict[str,Any]或None=None)→FlowResult|产品/身份门控后更新同一entry；`custom_components/epson_ef/config_flow.py:80`|
|Ef50OptionsFlow.async_step_init|async(self,user_input:dict[str,Any]或None=None)→FlowResult|轮询间隔选项；`custom_components/epson_ef/config_flow.py:148`|
|async_register_services|callback(hass)→None|send_key存在即早退；`custom_components/epson_ef/services.py:46`|
|async_unregister_services|callback(hass)→None|现存send_key/raw_request逐个移除；`custom_components/epson_ef/services.py:107`|
|async_get_config_entry_diagnostics|async(hass,entry)→dict[str,Any]|按键名脱敏支持字典；`custom_components/epson_ef/diagnostics.py:22`|

### 内部接口

|接口|签名/契约|证据|
|-|-|-|
|_async_get_stored_identity|async(hass,entry)→dict[str,str]；只读Store|`custom_components/epson_ef/__init__.py:37`|
|_async_find_entry_by_identity|async(hass,serial:str或None,host:str,port:int,*,exclude_entry_id:str或None=None)→ConfigEntry或None|`custom_components/epson_ef/__init__.py:46`|
|_async_get_base_id|async(hass,entry,api:EpsonApi,host:str,port:int)→tuple[str,str或None]|`custom_components/epson_ef/__init__.py:81`|
|_async_migrate_identity|(hass,entry,old_id:str,new_id:str)→bool；同步manager调用，部分冲突False|`custom_components/epson_ef/__init__.py:129`|
|_async_remove_legacy_entities|(hass,entry,base_id:str,host:str,port:int)→None；同步定向删除|`custom_components/epson_ef/__init__.py:179`|
|_async_update_listener|async(hass,entry)→None；reload当前entry|`custom_components/epson_ef/__init__.py:325`|
|_resolve_api|(hass,entity_id:str或None)，未标注返回类型；返回API或抛HomeAssistantError|`custom_components/epson_ef/services.py:23`|
|服务闭包|async send_key(call:ServiceCall)→None；async raw_request(call:ServiceCall)→None|`custom_components/epson_ef/services.py:51`、`custom_components/epson_ef/services.py:64`|

### 外部服务与事件

|入口|schema输入|结果/异常边界|证据|
|-|-|-|-|
|epson_ef.send_key|key必填str，entity_id可选str|大写KEYCODES或数字字符串int；未知键HomeAssistantError，API异常传播|`custom_components/epson_ef/services.py:51`、`custom_components/epson_ef/services.py:85`|
|epson_ef.raw_request|id必填str，params/entity_id可选str|解析目标在try前；仅request内Exception转error字典；总线事件|`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/services.py:97`|

目标省略时选首个已加载API；指定entity_id时通过registry所属config_entry_id查已加载上下文，代码不校验media_player域。闭包虽有list防御处理，公开schema只接受str，不构成列表输入承诺。证据：`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/services.py:53`、`custom_components/epson_ef/services.py:88`。

两个服务通过async_register_admin_service注册；有user_id调用受管理员包装器约束，无user_id自动化/脚本按代码注释放行。注册权限不提供命令/参数白名单，也不经过语义操作锁或coordinator提交。raw事件epson_ef_response字段为entity_id、id、response（原始结果或error文本），无request_id、脱敏调用、持久投递或请求关联保证；解析目标失败不发此事件，取消不由Exception分支担保转换。证据：`custom_components/epson_ef/services.py:15`、`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/services.py:75`、`custom_components/epson_ef/services.py:80`。

### 配置接口

user表单host/port/name/轮询间隔必填：host/name为str，port为int默认8080，间隔默认15，经int转换并限制5–300；没有额外host规范化或端口范围校验。重配仅host/port，options仅间隔；有效值优先options，再entry.data，再默认。证据：`custom_components/epson_ef/config_flow.py:68`、`custom_components/epson_ef/config_flow.py:131`、`custom_components/epson_ef/config_flow.py:154`、`custom_components/epson_ef/__init__.py:285`。

### 错误码与异常定义

|类型|语义|证据|
|-|-|-|
|cannot_connect|产品不可读或流程捕获EpsonApiError，回表单|`custom_components/epson_ef/config_flow.py:43`、`custom_components/epson_ef/config_flow.py:89`|
|cannot_identify / wrong_device|重配已知身份时serial缺失/不同|`custom_components/epson_ef/config_flow.py:102`|
|already_configured / reconfigure_successful|重复abort / 成功终态abort|`custom_components/epson_ef/config_flow.py:62`、`custom_components/epson_ef/config_flow.py:116`、`custom_components/epson_ef/config_flow.py:127`|
|ConfigEntryNotReady|setup产品None；首刷新错误由协调器/HA语义抛出并走后段清理|`custom_components/epson_ef/__init__.py:278`、`custom_components/epson_ef/__init__.py:293`|
|ConfigEntryError|不同设备、重复或身份迁移未全部成功|`custom_components/epson_ef/__init__.py:99`、`custom_components/epson_ef/__init__.py:107`、`custom_components/epson_ef/__init__.py:111`|
|HomeAssistantError|服务无已加载API、注册表目标无效、未知key|`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/services.py:60`|
|BaseException/清理错误|setup两个保护区处理异常与取消；不保证清理自身再次失败时原始异常及全部后续步骤|`custom_components/epson_ef/__init__.py:281`、`custom_components/epson_ef/__init__.py:305`|

## 开发指南

### 洞察

资源清理和持久身份迁移是不同边界；setup缺失serial可沿用expected，重配缺失serial则拒绝已知身份。真实HA ST已定义，不再只有离线替身，但本轮没有执行它们。证据：`custom_components/epson_ef/__init__.py:101`、`custom_components/epson_ef/config_flow.py:102`、`tests/system/test_identity.py:56`、`tests/system/test_lifecycle.py:162`。

### 扩展指南

新增平台同步PLATFORMS、退役表和装配断言；新增支持入口同步schema、注册/注销、目标解析和事件约定。失败路径验证首探测、首刷新、forward、取消、正常unload失败及多项服务。证据：`custom_components/epson_ef/__init__.py:25`、`custom_components/epson_ef/__init__.py:222`、`custom_components/epson_ef/services.py:20`、`tests/system/test_lifecycle.py:162`、`tests/system/test_lifecycle.py:188`、`tests/system/test_lifecycle.py:383`。

### 风格与约定

用manager更新entry和registry，避免按显示名清理；诊断新增身份字段需同步脱敏键，不能把raw事件称脱敏支持包。证据：`custom_components/epson_ef/config_flow.py:120`、`custom_components/epson_ef/__init__.py:264`、`custom_components/epson_ef/diagnostics.py:15`、`custom_components/epson_ef/services.py:75`。

### 设计哲学

集中所有权、稳定身份和显式旁路；管理员授权不等于固件操作安全，顺序补偿不等于跨Store/注册表事务。证据：`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/services.py:15`。

### 修改检查清单

- [ ] 身份来源、不同/缺失serial、地址变化、冲突重试按各入口分别核对；`tests/system/test_identity.py:14`、`tests/system/test_identity.py:56`、`tests/system/test_config_flow.py:46`。
- [ ] setup保护区清理、unload失败保留、多项服务与最终注销分支；`tests/system/test_lifecycle.py:162`、`tests/system/test_lifecycle.py:188`、`tests/system/test_lifecycle.py:339`、`tests/system/test_lifecycle.py:383`。
- [ ] 管理员/无user_id路径、raw事件与诊断键名脱敏边界；`tests/system/test_lifecycle.py:81`、`tests/system/test_lifecycle.py:133`、`tests/system/test_lifecycle.py:415`。

Gap Backfill覆盖模板全节及所有公共签名；双HA测试配置见 `.github/workflows/tests.yml:31`，执行结果以测试或设备记录为准，独立评审状态见元数据。[待确认: 目标设备与用户HA宿主的实际现场行为]，模拟设备边界见 `tests/system/conftest.py:41`。
