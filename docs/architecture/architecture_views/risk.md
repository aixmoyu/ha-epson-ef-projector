---
project: ha-epson-ef-projector
type: risk
description: "从当前代码登记原始服务、固件锁、状态新鲜度和物理故障等残余风险。已实现的清理、确认失败和验证门禁不再列为未修复缺陷。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 架构风险分析

优先级是代码审阅的维护建议，不是已测故障概率或漏洞等级。以下区分已实现保障、残余风险与物理设备待确认项；没有现场证据的吞吐、容量和 SLA 不填造。证据入口：`custom_components/epson_ef/`、`tests/fixtures/pjctl_contract.json:24`、`.github/workflows/tests.yml:25`。

## 稳定性与并发风险

|ID/优先级|触发与影响|当前缓解|残余边界/建议|代码证据|
|-|-|-|-|-|
|R-01/P1|raw/send_key与实体动作并发，可发危险命令或旁路状态提交|HA admin包装器|无命令白名单、不参与全部语义锁；调用方仍须理解固件命令，不能将管理员等同安全命令|`custom_components/epson_ef/services.py:15`、`custom_components/epson_ef/services.py:51`、`custom_components/epson_ef/services.py:64`|
|R-02/P1|对焦中断网或OFF失败，停止无法确认|完整focus锁、finally、独立OFF任务和shield|网络失败只能尽力停止，需真实机械故障验收；最终超容差已报错，不再描述为静默成功|`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:803`|
|R-03/P2|自动对焦通知后立刻定位，两次物理运动可能交叠|发送通知期间共用focus锁|通知不等待物理完成；可靠完成条件待确认|`custom_components/epson_ef/api.py:423`|

## 性能瓶颈风险

|ID/优先级|当前约束|剩余问题与建议|代码证据|
|-|-|-|-|
|R-04/P2|HA确认阶段有45s预算，含其HTTP/重试|初始探测、按键、后续刷新在外；快探测自身无整轮预算。不能把45s当整个开关机耗时上界|`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:159`|
|R-05/P2|可选批8s、每POST尝试2s；超时/不可达停批，成功前台探活解禁|固件cmdlock仍可能阻塞快请求；批预算取消与客户端超时不能撤销Binder调用。需现场时延测量，不能按客户端任务数推导吞吐|`custom_components/epson_ef/const.py:377`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:503`、`custom_components/epson_ef/coordinator.py:210`|

## 数据一致性风险

|ID/优先级|场景|当前保障|剩余边界|代码证据|
|-|-|-|-|-|
|R-06/P2|可选读失败或待机|结转最后已知字段；光源时长有measured_at和按电源状态派生的stale|并非所有字段都带新鲜度；on时灯时解析失败仍可沿用旧值而stale为False，不能把该标记当全面新鲜度判据|`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/api.py:307`、`custom_components/epson_ef/sensor.py:57`|
|R-07/P2|设备外部改变write-only状态|RestoreEntity与assumed_state，成功写入后更新|无可靠回读时无法自动校准；媒体静音的假定值不意味着整实体声明assumed_state|`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/select.py:114`、`custom_components/epson_ef/media_player.py:68`|
|R-08/P2|身份迁移部分注册表冲突|不提前保存完成身份，保留旧前缀，存在真实HA冲突重试测试|已成功注册表更新不回滚；始终无序列号仍有地址别名边界|`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:129`、`tests/system/test_identity.py:1`|
|R-16/P2|恢复数值为NaN、无穷或越界|部分number只作float转换并捕获ValueError|没有统一有限性/范围校验，不得写成全部“有效恢复值”均已验证|`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:143`、`custom_components/epson_ef/number.py:322`|

响应校验也不是所有原生异常的统一包装：resultCode转换仅捕获TypeError/ValueError，非有限数转int仍可能OverflowError；直接灯时解析和部分便利数值读取也保留原生异常边界。证据：`custom_components/epson_ef/api.py:228`、`custom_components/epson_ef/api.py:377`、`custom_components/epson_ef/api.py:566`。

正常语义写入成功后提交快照，旧读取按字段修订过滤；只保护本地提交先后，不隔离其他设备控制器的写入，也不赋予原始请求幂等事务。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/services.py:64`。

## 可用性风险

|ID/优先级|当前保障|仍未保证的范围|代码证据|
|-|-|-|-|
|R-09/P2|真实HA2024.12.0/2026.12.2系统测试；setup两段保护区回收资源|ST设备是模型；协调器构造在两段保护区之间，清理自身异常也影响回收；注册表不是事务|`.github/workflows/tests.yml:25`、`tests/system/conftest.py:40`、`custom_components/epson_ef/__init__.py:305`|
|R-10/P2|每配置项客户端/协调器，后续轮询及HA重试|宿主、网络、投影仪服务是依赖点；没有集成级副本、现场可用率或RTO/RPO保证|`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/coordinator.py:148`|

## 安全风险

|ID/优先级|保护与边界|建议|代码证据|
|-|-|-|-|
|R-11/P2|HTTP Digest使用固件公共内置凭据；不是每安装独享，也没有TLS|按可信局域网部署；不能误报为本项目用户密钥泄漏|`custom_components/epson_ef/const.py:79`、`custom_components/epson_ef/api.py:103`|
|R-12/P2|多设备原始服务未指定entity_id时选首个已加载项|需要确定目标的自动化显式定位；admin不解决错误目标与危险命令|`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/services.py:39`|
|R-17/P2|诊断按host/base_id/serial脱敏，认证只导出缓存布尔值|raw事件不经过相同脱敏出口，不应将全部原始响应当可公开附件|`custom_components/epson_ef/diagnostics.py:15`、`custom_components/epson_ef/diagnostics.py:54`、`custom_components/epson_ef/services.py:75`|

## 容量与扩展性风险

每项新增API、协调器、后台计划和七平台实体。仓库没有设备数上限、内存/CPU测量或固件并发容量数据；不能给出扩容阈值或预测。模型的全局锁仅模拟已记录串行行为，不证明硬件吞吐。证据：`custom_components/epson_ef/__init__.py:25`、`custom_components/epson_ef/__init__.py:270`、`tests/support/projector.py:288`、`tests/fixtures/pjctl_contract.json:25`。

## 技术债务

|ID/优先级|当前状态|建议|代码证据|
|-|-|-|-|
|R-13/P2|HA测试运行时有匹配固定约束；通用开发依赖未锁，action使用标签/分支|区分部分固定与完整可复现锁，不再称完全没有HA矩阵|`requirements-dev.txt:1`、`requirements-st-min.txt:1`、`requirements-st-current.txt:1`、`.github/workflows/hacs.yml:16`|
|R-14/P2|tools已纳入lint；diagnose默认只读，verify有HOME/设置/电源副作用并尽力恢复|工具不是无副作用检查；恢复失败会报错，原页面无法自动恢复|`.github/workflows/tests.yml:19`、`tools/diagnose_state.py:43`、`tools/verify_full.py:55`、`tools/verify_full.py:108`|
|R-15/P3|raw响应事件无request_id、持久化、ACK或重放|多调用关联和长期消费保证需另行设计，当前不能声称已有|`custom_components/epson_ef/services.py:75`|
|R-18/P2|独立协议预期来自冻结App/设备资料，时序与运动为场景模型；9项定向变异|模型不是通用固件仿真认证；定向变异不是全项目变异覆盖率，分支覆盖也不等于全条件覆盖|`tests/fixtures/pjctl_contract.json:24`、`tools/check_mutations.py:1`、`.coveragerc:2`|

## 已实现的保障

|历史问题|当前保障与证据|
|-|-|
|旧读覆盖新写/共享字典无通知|复制快照、字段修订和统一提交；`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`|
|位置元组和平台拼协议耦合|冻结具名声明及语义API；`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/button.py:51`|
|初始化中途失败或取消遗留资源|统一关闭任务/会话和运行时上下文；不是注册表事务；`custom_components/epson_ef/__init__.py:305`|
|电源过早确认/未确认静默返回|HA确认45s、剩余预算包裹探测、失败刷新并报错；`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/media_player.py:159`|
|对焦耗尽仍返回未收敛位置|最终超容差抛错；OFF安全清理保留；`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:803`|
|仅替身验证/工具不在门禁|独立HTTP、真实HA双版本ST、扩大lint、9项变异和95%报告总指标；`.github/workflows/tests.yml:18`、`.github/workflows/tests.yml:25`、`.github/workflows/tests.yml:52`|

本页是生成作者自检结果，未执行新的独立A2评审，也不声明本轮或远端CI运行成功。现场故障未知项仍见上述风险及`tests/fixtures/pjctl_contract.json:25`。
