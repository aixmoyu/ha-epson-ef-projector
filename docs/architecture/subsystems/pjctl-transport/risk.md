---
project: "ha-epson-ef-projector"
type: risk
description: "登记协议客户端内的超时、固件串行、解析与运动清理边界。将已修复的结果包装、确认预算和未收敛报错与剩余风险分开，跨模块总体风险见全局风险页。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块架构风险分析：pjctl-transport

本页只覆盖协议模块及其消费边界，跨模块风险见[全局风险](../../architecture_views/risk.md)，调用责任见[边界](boundaries.md)。概率、吞吐、P95、SLA及工作量无测量证据，以下优先级为源码静态维护建议；执行结果与独立评审状态分别核对。

## 模块内稳定性与并发风险

|风险 ID / 优先级|场景与触发|影响|当前缓解|剩余风险/建议|证据|
|-|-|-|-|-|-|
|PT-R1 / P1|运动中断网或OFF失败|无法确认物理停止|完整goto锁、finally、独立OFF任务抵御重复取消；停止失败不发下一脉冲|进行目标设备故障复验；协议成功也不能证明物理停止|`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:792`|
|PT-R2 / P2|低层focus方法/raw与goto交错|绕过完整操作锁|goto与auto_focus共用锁|低层step/start/stop无锁；调用方需协调，勿声称全入口互斥|`custom_components/epson_ef/api.py:705`、`custom_components/epson_ef/api.py:735`|
|PT-R3 / P2|auto_focus通知后立即移动|物理对焦可能仍运行|发送通知期间持focus锁|没有观测物理完成的条件；需固件证据|`custom_components/epson_ef/api.py:423`|

## 跨模块依赖风险

|风险 ID|方向/依赖|失效或漂移|影响|当前保障与改进方向|证据|
|-|-|-|-|-|-|
|PT-R4|平台/服务→API|绕过实体目录或直接request|危险变体、状态不提交|普通平台语义调用；raw无命令白名单，权限由服务层，不能称API全局安全拦截|`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/services.py:72`|
|PT-R5|API→const|参数/选项/实测假设漂移|写入失败或错误运动|具名字段与共享常量；扩展需核对消费者及实测注释|`custom_components/epson_ef/api.py:18`、`custom_components/epson_ef/const.py:189`|
|PT-R6|调用方→注入session|外部关闭或API关闭后再调用|会惰性自建并取得新所有权|close不关外部会话；明确所有权边界与再次调用行为|`custom_components/epson_ef/api.py:113`、`custom_components/epson_ef/api.py:119`|
|PT-R11|API↔协调器|未消费slow_read_blocked，或误以为超时解锁|后续可选请求继续排在固件阻塞后|当前协调器停批，成功前台探活清标记；兼容整包读取未采用该机制|`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:509`、`custom_components/epson_ef/coordinator.py:228`|

## 模块内性能瓶颈风险

|瓶颈 ID|位置/当前约束|触发与影响|建议及未确认量|证据|
|-|-|-|-|-|
|PT-R7 / P2|每POST默认10s，401可额外一次；普通probe无统一整轮预算|故障时一次探测可能包含多次请求|wait_for_state已有含HTTP/重试的总预算，API默认10s、HA传45s；初始probe/按键/刷新在外，不称整个电源动作硬45s|`custom_components/epson_ef/api.py:186`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:159`|
|PT-R8 / P2|get_settings/get_diagnostics逐项默认读取|工具直接调用可能长时间等待|不具协调器批预算/停批机制；按调用场景评估，不伪造性能阈值或工作量|`custom_components/epson_ef/api.py:428`、`custom_components/epson_ef/api.py:534`|
|PT-R12 / P2|固件cmdlock跨Binder执行|慢调用在客户端超时后继续占服务端资源，快请求也可受阻|停批减少可选请求积压；不保证端到端恢复时长，须故障网络实测|`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/const.py:377`|

## 模块内数据一致性风险

|风险 ID|场景|当前保障|剩余问题与建议|证据|
|-|-|-|-|-|
|PT-R9 / P2|结构或数字格式变化|request包装JSON/对象/response类型及resultCode转换的TypeError/ValueError；便利读可None|get_light_time数字仍可ValueError；resultCode或get_light_output的非有限数转int仍可OverflowError；不能称所有解析错误统一包装或降级|`custom_components/epson_ef/api.py:218`、`custom_components/epson_ef/api.py:377`、`custom_components/epson_ef/api.py:566`|
|PT-R10 / P2|对焦闭环不收敛或POS不可读|耗尽且偏差大抛命令失败；None转实体错误；容差内才提交实测值|报错不能回滚已移动位置；没有连续稳定读数检测|`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/number.py:234`|
|PT-R13 / P2|写已执行但回包丢失|API错误上抛，对焦仍尝试OFF|无设备事务/幂等键；不能因请求失败认定设备未改变|`custom_components/epson_ef/api.py:757`、`tests/unit/test_protocol_reference.py:250`|

正常路径：语义写成功→调用方提交快照→后续读取校准。异常路径：写已到设备而响应丢失→调用方不提交但设备可能已变；对焦报错只表达失败，不恢复旧位置。证据：`custom_components/epson_ef/number.py:234`、`custom_components/epson_ef/api.py:757`。

## 模块可用性风险

|故障域|组件/强依赖|恢复策略|可用率、冗余与RTO/RPO边界|证据|
|-|-|-|-|-|
|网络及设备HTTP/Binder|所有控制必须经该设备HTTP入口|便利读降级；后续请求可重新挑战认证；前台探活恢复可选读|集成无第二控制通路或冗余端点；没有可用率/RTO/RPO测量，不从单机注释推导全固件保证|`custom_components/epson_ef/api.py:103`、`custom_components/epson_ef/api.py:244`、`custom_components/epson_ef/api.py:285`|

## 模块内技术债务

|区域|债务/原因|严重度|偿还方向及证据|
|-|-|-|-|
|校验层次|set_setting校验选项，部分保留写方法仅编码；UI值域不是API通用校验|中等|扩展调用方前列明范围责任；`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/api.py:641`|
|整包兼容入口|共享探针但未采用read_slow_state阻塞信号|中等|按真实消费者决定是否收敛，不把当前工具能力冒充HA后台路径；`custom_components/epson_ef/api.py:428`、`custom_components/epson_ef/api.py:534`|
|机械完成观测|固定暂停、通知响应不能证明停稳或动作完成|中等|补固件可观测证据后再设计检测；`custom_components/epson_ef/api.py:423`、`custom_components/epson_ef/api.py:802`|

已包装的resultCode转换TypeError/ValueError、已修复的确认阶段预算越界和未收敛仍成功返回，不再列为未修复事实。固定0.45s暂停已与const更正一致，不再沿用“注释两次稳定但实现不一致”的旧债务。证据：`custom_components/epson_ef/api.py:228`、`custom_components/epson_ef/api.py:324`、`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/const.py:213`。
