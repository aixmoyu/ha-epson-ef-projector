---
project: "ha-epson-ef-projector"
type: risk
description: "登记共享状态、后台诊断、具名目录及RGB写入的模块风险。将当前字段修订、任务回收与停批措施和外部控制、新鲜度及参数校验边界分开，跨模块总体风险见全局页。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块架构风险分析：state-coordinator

本页围绕[模块边界](boundaries.md)，完整跨模块风险见[全局风险](../../architecture_views/risk.md)。概率、吞吐、SLA、容量和工作量没有现场测量；优先级为静态维护建议，不冒充运行结论。沿用先前跳过独立评审的决定，未经独立验证，执行结果以测试记录为准。

## 模块内稳定性与并发风险

|风险 ID/优先级|触发及影响|当前缓解|剩余边界与建议|证据|
|-|-|-|-|-|
|SC-R01 / P2|换代时旧任务仍在取消，晚回包可能污染快照|发布前generation/stopping检查；取消中任务在集合保留；关闭gather|不能以本地任务结束证明固件Binder已停止；继续核对故障时序|`custom_components/epson_ef/coordinator.py:184`、`custom_components/epson_ef/coordinator.py:230`、`custom_components/epson_ef/coordinator.py:248`|
|SC-R02 / P2|RGB旧缓存或公开方法接收非法channel|锁内整组读改写；缺失/格式坏三值拒写，0 0 0合法|无channel范围/数值范围及外部写同步保证；扩展调用方前明确责任|`custom_components/epson_ef/coordinator.py:124`、`custom_components/epson_ef/coordinator.py:135`|

## 跨模块依赖风险

|风险 ID|方向/对象|漂移场景|影响|当前保障及改进方向|证据|
|-|-|-|-|-|-|
|SC-R03|平台/API→const|键、选项、动作或子索引变动漏消费者|实体/翻译/计划不一致|冻结具名字段避免位置宽度问题；仍须同步契约与装配|`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/api.py:490`、`custom_components/epson_ef/select.py:49`|
|SC-R04|服务/其他控制→设备|raw写不参与语义锁和commit，物理遥控也可改状态|版本账本无法感知外部写入|统一commit只保护本地顺序；权限/原始旁路见全局风险，不能写成设备事务|`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/coordinator.py:61`|
|SC-R08|协调器↔API|混淆单项超时标记与外层预算取消|继续给固件阻塞调用排队，或误报解锁|当前消费slow_read_blocked停批；成功前台产品探活清标记；批取消本身不一定设置标记|`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:509`、`custom_components/epson_ef/coordinator.py:215`、`custom_components/epson_ef/coordinator.py:228`|

## 模块内性能瓶颈风险

|瓶颈 ID|当前约束|触发及影响|建议/未确认量|证据|
|-|-|-|-|-|
|SC-R05 / P2|8s批预算、2s每POST尝试、0.2s单项让步；唤醒27条|完整计划可能跨快轮，认证或网络慢增加等待|游标在await前推进；客户端task独立不保证快请求不被固件cmdlock阻塞，不填造P95/吞吐阈值|`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/const.py:377`、`custom_components/epson_ef/api.py:473`|

## 模块内数据一致性风险

|风险 ID|场景/当前保障|潜在问题|改进方向|证据|
|-|-|-|-|-|
|SC-R06 / P2|失败字段结转，字段版本拒绝读取开始后的较新本地提交被旧值覆盖|没有逐字段TTL/来源时间；同代读结果不是设备时间全排序；旧值可长期保留|明确最后已知语义；勿用property或待机stale提示冒充统一实时性|`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:164`、`custom_components/epson_ef/sensor.py:57`|
|SC-R07 / P2|恢复只补缺失键，成功commit通知全部监听者|存在但格式坏的键不恢复；本接口不校验有限性/范围，恢复值与读数未标来源|校验责任指向平台，后续新读校准；不声称已有通用恢复验证|`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:143`|
|SC-R09 / P2|账本接受field_revision<=poll_revision，等于仍可更新|若误改为严格小于，会让同版本开始的新读无法校准|保持相等边界，避免永久乐观覆盖|`custom_components/epson_ef/coordinator.py:75`、`tests/unit/test_coordinator_conditions.py:31`|

正常路径：语义写成功→本地字段版本递增→复制快照→通知；早已发出的读取返回后仅接受未被新提交的字段。异常路径：写已执行但回包丢失→调用方不提交，设备与快照可暂时不同；后续新读仍可校准。此机制无跨设备事务。证据：`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/number.py:106`、`tests/unit/test_protocol_reference.py:250`。

## 模块可用性风险

|故障域/组件|当前恢复策略|冗余及指标边界|证据|
|-|-|-|-|
|每配置项协调器、HA生命周期、设备API|不可达使快刷新失败并取消诊断；可选失败只保留字段；重连/唤醒使诊断立即due|无独立副本或第二设备控制通路；未给出可用率/RTO/RPO，健康成功不代表所有可选字段新鲜|`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/coordinator.py:166`|
|关闭期间诊断任务|stopping禁止新诊断，换代取消并gather集合后交父类关闭，入口随后closeAPI|等待的是客户端任务，不是固件Binder事务完成；无工作量/恢复时长测量|`custom_components/epson_ef/coordinator.py:248`、`custom_components/epson_ef/__init__.py:333`|

## 模块内技术债务

|区域|债务/原因|严重度|偿还方向及证据|
|-|-|-|-|
|快照类型|dict[str,Any]与字符串键，非通用深拷贝/运行时模式校验|中等|随实际扩展核对消费者契约；`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`|
|新鲜度|缺逐字段TTL和恢复来源标签|中等|先明确用户需求及失效策略，不将健康与实时性混同；`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/coordinator.py:164`|
|固件语义|启动模式/色温部分映射未确认，曝光受实测约束|中等|保留只读/未暴露状态及旧结论，不能凭命名补标签或写能力；`custom_components/epson_ef/const.py:89`、`custom_components/epson_ef/const.py:137`|

状态回退、同步整批慢轮和RGB并发丢更新已有字段版本、后台任务和整组锁缓解；本页不再将其写成未修复事实。剩余未知为故障网络与外部控制下的端到端行为，而非凭源码即可得出的容量/时延保证。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:135`、`custom_components/epson_ef/coordinator.py:194`。
