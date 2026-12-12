---
project: "ha-epson-ef-projector"
type: boundaries
description: "协调器拥有可读快照、字段修订、成功提交及后台诊断任务生命周期。const 提供具名不可变声明与固件实测约束；请求编码和慢读阻塞信号归API，实体展示与恢复值校验归平台。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块边界：state-coordinator

## 模块范围

|维度|本模块负责|其他模块负责|证据|
|-|-|-|-|
|状态所有权|复制根/settings/diag，字段修订合并，成功提交与通知|平台转换输入和展示；不可读值由各自RestoreEntity持有|`custom_components/epson_ef/coordinator.py:26`、`custom_components/epson_ef/coordinator.py:61`|
|读取编排|快探测、后台预算/续读、消费阻塞标记、代际隔离和关闭等待|API构造去重计划、请求/解码及设置/清除slow_read_blocked|`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/api.py:285`|
|目录契约|具名字段、稳定键/选项/动作、范围常量与实测限制|平台按目录装配实体；API编码固件命令|`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/api.py:403`|
|共享写操作|RGB整组缓存读改写互斥、成功后整组提交|API将整组编码发送；number选择合法目录通道|`custom_components/epson_ef/coordinator.py:135`、`custom_components/epson_ef/number.py:292`|
|恢复补缺|仅settings键缺失时接收恢复值并发布|HA持久化读取、数值转换及范围/有限性校验责任不在此接口|`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/number.py:81`|

## 上下游总览

```text
entry-core ──构造/首刷/关闭──> coordinator ──probe、plan、单项read──> API
entity-platforms ──快照/commit/restore/RGB──> coordinator ──通知──> 实体监听者
API / platforms / entry ──消费声明与参数──> const
API慢读超时标记 ──> coordinator停批；成功前台产品探活 ──> API清标记
```

依据：`custom_components/epson_ef/__init__.py:289`、`custom_components/epson_ef/coordinator.py:153`、`custom_components/epson_ef/coordinator.py:228`、`custom_components/epson_ef/select.py:90`、`custom_components/epson_ef/api.py:285`、`custom_components/epson_ef/api.py:490`。

## 上游依赖（Inbound / 谁依赖我）

|依赖方|交互方式|契约/调用点|
|-|-|-|
|entry-core|构造、种入product、await首刷/关闭|options优先取得间隔后注入；失败/取消先关闭协调器再关API，正常卸载要求平台成功。`custom_components/epson_ef/__init__.py:284`、`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:329`|
|entity-platforms|property读快照，同步commit/restore，await RGB|写成功后提交；restore仅补缺；所有通道读取同一RGB。`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/number.py:89`、`custom_components/epson_ef/number.py:274`|
|pjctl-transport|静态消费const具名目录|API依赖const，不导入coordinator；协议计划使用get_command。`custom_components/epson_ef/api.py:18`、`custom_components/epson_ef/api.py:490`|
|verification-harness|真实生产对象/HA替身及系统测试|已有条件断言覆盖diag-only due、相等版本、停止保护；具体执行结果另查测试记录。`tests/unit/test_coordinator_conditions.py:18`、`tests/unit/test_coordinator_conditions.py:31`、`tests/unit/test_coordinator_conditions.py:59`|

## 下游依赖（Outbound / 我依赖谁）

|对象|目的/机制|依赖及降级|证据|
|-|-|-|-|
|EpsonApi|await探针/单项慢读/RGB写，同步读取计划|快探测不可达转UpdateFailed；命令拒绝按off；可选失败不代表整机离线|`custom_components/epson_ef/coordinator.py:153`、`custom_components/epson_ef/coordinator.py:222`|
|HA DataUpdateCoordinator|快轮调度、健康、监听及父类关闭|强运行依赖；commit不代替健康更新|`custom_components/epson_ef/coordinator.py:41`、`custom_components/epson_ef/coordinator.py:93`、`custom_components/epson_ef/coordinator.py:256`|
|asyncio|Lock、后台Task、timeout、取消/gather|强运行依赖；本地取消不能撤销固件Binder|`custom_components/epson_ef/coordinator.py:51`、`custom_components/epson_ef/coordinator.py:215`、`custom_components/epson_ef/const.py:377`|

## 防腐层与协议转换

协调器不解析pjctl JSON/Digest，仅接收API的状态和root/settings/diag patch，复制合并后发布。const是数据声明契约，没有DDD聚合或数据库；API编码与平台展示不反向混入协调器。字段修订只保护本地提交后的旧读竞争，不构成设备事务。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/const.py:17`、`custom_components/epson_ef/api.py:503`。

## 边界变更记录

|日期|重建确认内容|根因/证据|关联工件|
|-|-|-|-|
|2026-12-12|补齐版本相等边界、diag-only due、慢读停批/前台解禁、批预算取消与任务集合关闭区别|`custom_components/epson_ef/coordinator.py:75`、`custom_components/epson_ef/coordinator.py:105`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/coordinator.py:248`|[设计](module_design.md)、[风险](risk.md)、[功能树](function_tree.yml)|

日期是本轮知识重建日期，不推断改动原始发生日。产物沿用先前跳过独立评审的决定，未经独立验证。

## 全局功能树合并映射

六项业务能力及全局挂钩保持，新增机制仅细化为point/spec/constraint；映射与[模块功能树](function_tree.yml)一致，供[全局树](../../architecture_views/function_tree.yml)合并回写。

|本模块 ID|全局 ID|当前入口证据|
|-|-|-|
|SC-STATE-01|G-HEALTH|健康/电源刷新；`custom_components/epson_ef/coordinator.py:148`|
|SC-STATE-02|G-DIAGNOSTICS|后台诊断及关闭；`custom_components/epson_ef/coordinator.py:194`、`custom_components/epson_ef/coordinator.py:248`|
|SC-STATE-03|G-SC-STATE-03|成功发布；`custom_components/epson_ef/coordinator.py:86`|
|SC-STATE-04|G-SC-STATE-04|恢复补缺；`custom_components/epson_ef/coordinator.py:118`|
|SC-STATE-05|G-COLOR-GAIN|共享RGB读改写；`custom_components/epson_ef/coordinator.py:135`|
|SC-STATE-06|G-SC-STATE-06|能力声明；`custom_components/epson_ef/const.py:17`|
