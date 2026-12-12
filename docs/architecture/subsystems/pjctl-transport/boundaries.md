---
project: "ha-epson-ef-projector"
type: boundaries
description: "协议模块提供 pjctl HTTP/Digest、响应解释、语义控制和对焦闭环。它拥有连接、认证、对焦锁与慢读阻塞标记；HA 状态发布、任务调度与注册表由其他模块负责。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块边界：pjctl-transport

## 模块范围

|维度|本模块负责|其他模块负责|证据|
|-|-|-|-|
|核心职责|负载编码、Digest、结构校验、错误分类、语义读写、对焦停止清理|HA 配置/服务授权/实体属性/诊断调度|`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/api.py:735`|
|数据所有权|会话引用及所有权、challenge/nonce-count、focus 锁、slow_read_blocked|coordinator 快照及字段版本；实体恢复属性|`custom_components/epson_ef/api.py:95`、`custom_components/epson_ef/coordinator.py:61`|
|业务规则|已声明设置值域、固件参数与读取投影、绝对对焦算法|UI 范围/翻译/身份；RGB 缓存读改写；HA 电源操作锁与确认配置|`custom_components/epson_ef/api.py:403`、`custom_components/epson_ef/coordinator.py:135`、`custom_components/epson_ef/media_player.py:159`|

## 上下游总览

```text
配置流/装配 ──身份、产品、close──┐
协调器 ──probe、plan、slow patch─┤
实体平台 ──语义读写/对焦─────────┼→ EpsonApi → aiohttp HTTP/Digest → pjctl cmdlock / Binder
原始服务 ──request / key────────┤      ↑
工具/协议模型测试 ──────────────┘    const 具名声明和实测常量
```

调用点：`custom_components/epson_ef/config_flow.py:42`、`custom_components/epson_ef/__init__.py:274`、`custom_components/epson_ef/coordinator.py:153`、`custom_components/epson_ef/button.py:53`、`custom_components/epson_ef/services.py:72`、`tools/verify_full.py:21`、`tests/unit/test_protocol_reference.py:59`。

## 上游依赖（Inbound / 谁依赖我）

|依赖方|方式|契约与证据|
|-|-|-|
|entry-core|直接构造/await|产品、序列号、close；HA 装配自建会话，没有注入 HA 共享 session。`custom_components/epson_ef/__init__.py:274`、`custom_components/epson_ef/__init__.py:277`、`custom_components/epson_ef/__init__.py:98`|
|state-coordinator|同步构造计划、await 快探针/单项慢读|API 只返回 patch；协调器消费 slow_read_blocked 停批，拥有 8s 批预算和续读游标。`custom_components/epson_ef/coordinator.py:195`、`custom_components/epson_ef/coordinator.py:222`、`custom_components/epson_ef/coordinator.py:228`|
|entity-platforms|await 语义动作|具名按钮分派，设置校验，number 使用最终对焦读回；HA 电源确认传 45s，未确认刷新后抛错。`custom_components/epson_ef/button.py:53`、`custom_components/epson_ef/number.py:234`、`custom_components/epson_ef/media_player.py:159`|
|原始服务|直接 request / send_keyevent|旁路语义操作锁和值域，不提交共享快照；API 不替服务做 HA 权限校验。`custom_components/epson_ef/services.py:51`、`custom_components/epson_ef/services.py:64`|
|verification-harness|加载生产类、HTTP 模型或真机工具|工具可独立加载无 HA 依赖的 API；现有模型测试检查协议、超时和 session 所有权，执行结果另查测试记录。`tools/verify_full.py:21`、`tests/unit/test_protocol_reference.py:59`、`tests/unit/test_protocol_reference.py:241`|

## 下游依赖（Outbound / 我依赖谁）

|对象|目的|机制|依赖及证据|
|-|-|-|-|
|aiohttp|连接及响应|异步 POST；默认每尝试 10s|网络操作强依赖，便利读可返回 None。`custom_components/epson_ef/api.py:119`、`custom_components/epson_ef/api.py:211`|
|pjctl 固件|执行命令|HTTP + 公共固件 Digest；服务端全局 cmdlock 覆盖 Binder|核心控制强依赖；客户端取消不等于服务器解锁。`custom_components/epson_ef/api.py:103`、`custom_components/epson_ef/api.py:285`|
|const|语义目录、参数及实测限制|只依赖具名数据和常量，不依赖 coordinator|编码强契约。`custom_components/epson_ef/api.py:18`、`custom_components/epson_ef/const.py:17`|
|asyncio|锁、确认预算、对焦清理|Lock / wait_for / create_task / shield|运行强依赖，不建立独立进程或持久队列。`custom_components/epson_ef/api.py:110`、`custom_components/epson_ef/api.py:324`、`custom_components/epson_ef/api.py:760`|

## 防腐层与协议转换

API 将请求变为 id/size/params，响应先校验对象、非 null response 的字符串类型及 resultCode，再由语义方法解码。便利读一般捕获 EpsonApiError；直接灯时读取仍可抛 ValueError；probe 按活性上下文解释电源。SlowRead 将一个命令结果投影至 root/settings/diag 多目标，API 不直接发布 HA 快照。该模块是具体设备适配器，没有独立 DDD 聚合、Repository 或数据库。证据：`custom_components/epson_ef/api.py:186`、`custom_components/epson_ef/api.py:218`、`custom_components/epson_ef/api.py:371`、`custom_components/epson_ef/api.py:503`。

## 边界变更记录

|日期|重建确认的边界|触发/依据|关联工件|
|-|-|-|-|
|2026-12-12|补齐协议错误包装、确认总预算、慢读阻塞信号及未收敛失败；调度/发布仍在模块外|`custom_components/epson_ef/api.py:228`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/api.py:509`、`custom_components/epson_ef/api.py:803`|[模块设计](module_design.md)、[风险](risk.md)、[功能树](function_tree.yml)|

日期为知识重建日期，不推断原始决策日期。本轮为生成者源码核对，沿用先前跳过独立评审的决定，未经独立验证。

## 全局功能树合并映射

保留八项业务能力及既有全局挂钩，新增失败条件挂在原 function 下，不新增业务能力。全局合并入口为 [全局功能树](../../architecture_views/function_tree.yml)；本模块挂钩与 [功能树](function_tree.yml) 同步。

|本模块 ID|全局 ID|能力入口证据|
|-|-|-|
|PT-101|G-PT-101|发送认证命令；`custom_components/epson_ef/api.py:173`|
|PT-102|G-HEALTH|状态探测与确认；`custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:318`|
|PT-103|G-PT-103|身份读取；`custom_components/epson_ef/api.py:336`|
|PT-104|G-DIAGNOSTICS|去重计划及单项投影；`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/api.py:503`|
|PT-105|G-PT-105|画面/氛围语义写入；`custom_components/epson_ef/api.py:403`|
|PT-106|G-FOCUS|定位与安全停止；`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`|
|PT-107|G-REMOTE-ACTIONS|按键及几何动作；`custom_components/epson_ef/api.py:410`|
|PT-108|G-PT-108|连接生命周期；`custom_components/epson_ef/api.py:113`|
