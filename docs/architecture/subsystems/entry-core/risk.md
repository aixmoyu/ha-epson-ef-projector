---
project: ha-epson-ef-projector
type: risk
description: "登记接入模块的身份顺序更新、资源保护区、管理员原始通道和键名脱敏残余风险。已实现的 setup 异常/取消资源补偿和真实 HA ST 不再记作缺失，仍不扩写为持久化事务或现场验收保证。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块架构风险分析

全局运行故障见[全局风险](../../architecture_views/risk.md)。以下优先级是静态维护建议，概率、现场耗时、RTO/RPO均无测量；定义ST不证明本轮执行或真机通过。证据：`.github/workflows/tests.yml:31`、`tests/system/conftest.py:41`。

## 模块内稳定性与并发风险

|ID / 优先级|当前场景/影响|当前保障|剩余边界与建议|
|-|-|-|-|
|EC-R01 / P2|资源清理不是全构造期/任意二次故障的事务|两个BaseException区覆盖产品/身份和首刷新到平台/服务/监听；finally关闭诊断/API并清上下文|coordinator构造在第二try外；清理await自身抛错可中断后续或替换原错；按实际保护区描述，不能继续写forward无清理；`custom_components/epson_ef/__init__.py:276`、`custom_components/epson_ef/__init__.py:289`、`custom_components/epson_ef/__init__.py:305`|

## 跨模块依赖风险

|ID|方向/场景|当前保障|剩余问题/证据|
|-|-|-|-|
|EC-R02|支持服务→API：raw/键通道绕过语义操作锁和快照提交|管理员包装器限制有用户身份调用；无user_id自动化按注释放行|无命令/参数白名单，可干扰语义动作/状态，授权不等于命令安全；`custom_components/epson_ef/services.py:15`、`custom_components/epson_ef/services.py:51`、`custom_components/epson_ef/services.py:64`|
|EC-R03|入口→HA/API：矩阵以外框架或真机行为差异|真实HA双版本ST已有setup、权限、迁移和失败断言|另一端仍是模拟设备；不宣称支持所有版本或真实现场；`.github/workflows/tests.yml:31`、`tests/system/conftest.py:41`、`tests/system/test_lifecycle.py:162`|

## 模块内性能瓶颈风险

配置流顺序读产品/serial，setup随后还有首刷新；本模块没有包住整轮流程的总超时。单请求/协调器预算不能改写为用户流程整体完成时限，现场耗时未知。证据：`custom_components/epson_ef/config_flow.py:44`、`custom_components/epson_ef/__init__.py:277`、`custom_components/epson_ef/__init__.py:293`。

## 模块内数据一致性风险

|ID / 优先级|场景|保障及残余问题|建议/证据|
|-|-|-|-|
|EC-R04 / P2|实体/设备迁移部分冲突或后续Store/entry更新失败|ValueError令迁移False，阻止新Store身份；成功项不回滚，Store保存和entry更新也按顺序|保留旧identity用于重试剩余项；不能声称原子；`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:146`、`custom_components/epson_ef/__init__.py:165`、`tests/system/test_identity.py:56`|
|EC-R05 / P2|serial长期缺失、地址别名或暂时不可读|初次固定host:port；setup可沿用expected，reconfigure已知身份时缺失拒绝|缺serial的不同地址不能可靠判同机，host比较无规范化；按入口解释；`custom_components/epson_ef/__init__.py:46`、`custom_components/epson_ef/__init__.py:94`、`custom_components/epson_ef/__init__.py:119`、`custom_components/epson_ef/config_flow.py:102`|

正常路径：registry迁移→Store保存→entry.unique_id更新；异常：ValueError冲突后其他项可已成功，新身份不落盘，清除冲突后用保存旧前缀重试。setup资源补偿不恢复已迁移标识、Store写入或退役实体删除。证据：`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:129`、`custom_components/epson_ef/__init__.py:266`、`custom_components/epson_ef/__init__.py:305`、`tests/system/test_identity.py:56`。

## 模块可用性风险

|ID|故障域|恢复/当前保障|剩余边界与证据|
|-|-|-|-|
|EC-R06|服务注册/目标|多项卸载保留共享服务，末项才注销；无entity_id选首API|仅send_key存在即跳过注册，不能自修“只有send_key”；多设备宜显式目标；`custom_components/epson_ef/services.py:39`、`custom_components/epson_ef/services.py:48`、`custom_components/epson_ef/__init__.py:335`、`tests/system/test_lifecycle.py:188`|
|EC-R07|raw响应与隐私|request内Exception转error并发事件|目标解析/取消无事件保证；无request_id、持久投递或脱敏调用；调用者处理服务异常且自行关联/保护响应；`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/services.py:75`|

正常unload返回False时保留上下文、诊断和会话，避免卸载失败却关闭活客户端；成功路径若shutdown/close自身异常仍会传播，没有本模块RTO/RPO保证。证据：`custom_components/epson_ef/__init__.py:329`、`tests/system/test_lifecycle.py:383`。

## 模块内技术债务

|区域|债务/边界|建议与证据|
|-|-|-|
|退役表|需持续维护domain/后缀和两个身份前缀，错误声明会漏清或误清本项|联动新旧装配和定向清理回归；`custom_components/epson_ef/__init__.py:222`、`custom_components/epson_ef/__init__.py:253`、`tests/unit/test_regressions.py:249`|
|诊断脱敏|按host/base_id/serial键递归处理，不是任意字符串内容过滤；raw事件另走未脱敏通道|新敏感字段同步键集合，报告时区分两入口；`custom_components/epson_ef/diagnostics.py:15`、`custom_components/epson_ef/diagnostics.py:30`、`custom_components/epson_ef/services.py:75`|
|身份注释|docstring的“不存ConfigEntry”只说明元数据Store，当前serial仍更新unique_id|以实际分支为准，勿据注释声称entry恒不改；`custom_components/epson_ef/__init__.py:84`、`custom_components/epson_ef/__init__.py:115`|
|目标注释|_resolve_api写media_player但代码只检查registry所属已加载entry|schema/文档按实际接受范围写，不新增域限制事实；`custom_components/epson_ef/services.py:23`|

表内ST描述当前定义与检查入口，执行结果和独立评审状态分别核对。
