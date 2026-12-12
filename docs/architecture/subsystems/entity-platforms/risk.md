---
project: ha-epson-ef-projector
type: risk
description: 限定实体平台的状态投影、恢复和操作接口风险。区分已修复的确认/未收敛失败语义与设备端及原始服务旁路边界，全局部署风险不在本页重复评级。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块架构风险分析

本页概率、SLA与工作量没有现场数据，不填虚构数值；优先级是代码审阅建议。全局边界见[全局风险](../../architecture_views/risk.md)，本模块范围见[边界](boundaries.md)。已有测试作为可执行验证入口，结果以执行记录为准。

## 模块内稳定性与并发风险

|风险ID|场景/触发|模块内影响|概率/严重度/优先级|当前缓解|建议/状态与证据|
|-|-|-|-|-|-|
|EP-R01|遥控器、原始服务与电源/静音动作交错|操作结果或本地假定值漂移|未知/中/P2|媒体各自power/mute锁|锁不覆盖外部来源，保留确认/假定说明；开放；`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/media_player.py:203`、`custom_components/epson_ef/services.py:51`|
|EP-R02|无读氛围/图案并发目标写入|本地最后响应顺序不等于设备外部真实状态|未知/中/P2|成功才更新，无失败翻转|有实际并发需求再评估每能力完整串行；开放；`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/switch.py:183`、`custom_components/epson_ef/select.py:125`、`custom_components/epson_ef/number.py:339`|

## 跨模块依赖风险

|风险ID|方向/对象|失效场景及影响|当前保障|建议/证据|
|-|-|-|-|-|
|EP-R03|平台→API对焦|网络中断使OFF不能确认物理停止|API锁、finally独立OFF/shield；未收敛/停止失败已抛错，实体不发布失败位置|真机网络故障验收；不再列“未收敛静默成功”；`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:803`|
|EP-R04|平台→协调器/目录|键、翻译、范围或revision契约变更影响状态/标识|具名声明、统一commit/restore和35实体断言|联动改消费者与遗留清理；`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/coordinator.py:86`、`tests/unit/test_state_and_entities.py:349`、`custom_components/epson_ef/__init__.py:179`|
|EP-R05|平台→HA/RestoreEntity|不同HA版本的状态恢复/序列化边界|真实HA双版本ST，含序列化Store恢复|不泛化为全部异常值或现场重启已验收；`tests/system/test_lifecycle.py:434`、`.github/workflows/tests.yml:30`|

## 模块内性能瓶颈风险

|瓶颈ID|位置|当前约束/指标|触发与影响|建议/工作量|证据|
|-|-|-|-|-|-|
|EP-P01|媒体电源操作|确认45s仅内部预算；没有整动作墙钟上限/P95|前置探测、按键、后续刷新及锁等待仍增延迟|按实测再评估完整预算；工作量未知|`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/const.py:74`|
|EP-P02|写后刷新|select和可读number会等待协调器刷新，switch只commit|设备持锁影响await完成；快照property本身无I/O|区分本地发布与设备校准延迟；工作量未知|`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/number.py:106`、`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/const.py:377`|

## 模块内数据一致性风险

|风险ID|场景/一致性|当前保障|潜在问题/影响|概率/建议|证据|
|-|-|-|-|-|-|
|EP-R06|数值历史恢复|跳过unknown/unavailable和ValueError；可读仅缺失时种入|仅float转换接受NaN/Infinity/超范围；不保证有限、整数或步长；可能污染显示/序列化|概率未知；考虑finite+范围校验并验证兼容|`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:143`、`custom_components/epson_ef/number.py:322`、`custom_components/epson_ef/coordinator.py:118`|
|EP-R07|静音/氛围/图案最后已知值|开关on/off、模式现选项、静音bool校验；无读通路本地保存|外部控制无法自动校准；媒体整体没有显式assumed_state|概率未知；明确来源，不伪造回读|`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/select.py:114`、`custom_components/epson_ef/media_player.py:68`、`custom_components/epson_ef/media_player.py:203`|
|EP-R08|可选读陈旧|失败保留；灯时有measured_at和按data.state派生的stale|on但灯时解析失败沿用旧值时stale仍可能False；其他可选字段没有统一逐字段TTL|概率未知；评估统一新鲜度|`custom_components/epson_ef/sensor.py:57`、`custom_components/epson_ef/sensor.py:96`、`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:161`|
|EP-R09|直接绕HA调用number方法|HA元数据声明范围，平台转int|本地不统一范围校验；氛围API会clamp而实体保存输入int，可能不同|概率未知；仅在有直接调用需求时补合同校验|`custom_components/epson_ef/number.py:106`、`custom_components/epson_ef/number.py:339`、`custom_components/epson_ef/api.py:594`|

正常路径：语义写成功→共享commit或本地假定更新→后续可读校准。失败路径：API失败不提交；电源已提交乐观state后确认失败会刷新再报错；外部写或raw完全不参加字段修订。证据：`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/services.py:64`。

## 模块可用性风险

|故障域|组件/当前行为|可用性与恢复边界|证据|
|-|-|-|-|
|设备不可达|默认实体随coordinator不可用；按钮/连通性始终available|连通性is_on表达健康；按钮执行报错，available不代表设备可达；无本模块副本/SLA|`custom_components/epson_ef/entity.py:13`、`custom_components/epson_ef/button.py:47`、`custom_components/epson_ef/binary_sensor.py:41`|
|宿主恢复缺历史记录|本地值回到代码初始None/False；可读值待刷新|RestoreEntity依赖HA存储，目标可用率/RTO/RPO未知；不能把本模块当冗余系统|`custom_components/epson_ef/switch.py:124`、`custom_components/epson_ef/media_player.py:45`、`custom_components/epson_ef/number.py:320`|

## 模块内技术债务

|区域|债务/原因|严重度|建议与证据|
|-|-|-|-|
|RestoreEntity数值|解析与语义校验分离不完整|中|finite/范围/步长统一策略须兼容实时优先；`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:143`、`custom_components/epson_ef/number.py:322`|
|数值输入异常|int(value)在API异常转换外；各API校验程度不同|中|真实需求下统一验证/错误文案；不声称当前全部错误已转换；`custom_components/epson_ef/number.py:106`、`custom_components/epson_ef/api.py:403`|
|不可读状态来源|静音本地推断但媒体整体未显式assumed|轻|评估属性级来源说明，避免改变电源真实状态语义；`custom_components/epson_ef/media_player.py:43`、`custom_components/epson_ef/media_player.py:68`、`custom_components/epson_ef/media_player.py:203`|

Gap Backfill：已覆盖模板六类风险，未知概率、容量及SLA保持未知；对焦/电源的已修复失败语义仅列当前保障，不列未修复缺陷。作者自检未经独立评审，真实硬件边界待确认：`tests/fixtures/pjctl_contract.json:25`。
