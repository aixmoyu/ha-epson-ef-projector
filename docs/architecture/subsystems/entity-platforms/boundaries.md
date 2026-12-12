---
project: ha-epson-ef-projector
type: boundaries
description: 七类HA实体从共享快照投影状态，并把动作交给语义API或协调器。公共基类统一身份与设备信息，平台保留恢复及电源/静音操作锁；轮询、协议编码和身份迁移属于其他模块。
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块边界

## 模块范围

|维度|本模块负责|边界外职责与证据|
|-|-|-|
|平台接入|8个源文件：entity.py及七个平台，装配35实体；`custom_components/epson_ef/__init__.py:25`、`custom_components/epson_ef/switch.py:29`、`custom_components/epson_ef/number.py:41`|入口创建对象图、转发平台和清理遗留实体；`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/__init__.py:179`|
|身份与状态|EpsonEntity生成unique_id、DeviceInfo；可读property只读快照，不发请求；`custom_components/epson_ef/entity.py:22`、`custom_components/epson_ef/select.py:71`|base_id选择、注册表迁移归entry-core；快照复制/修订/发布归协调器；`custom_components/epson_ef/__init__.py:81`、`custom_components/epson_ef/coordinator.py:61`|
|控制与恢复|平台做值映射、错误转换、成功提交及各类RestoreEntity恢复；电源/静音锁在媒体实体；`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/switch.py:126`|HTTP/Digest和对焦锁/闭环归API；RGB完整读改写锁归协调器；管理员raw服务旁路此层；`custom_components/epson_ef/api.py:173`、`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/coordinator.py:135`、`custom_components/epson_ef/services.py:64`|

## 上下游总览

```text
entry-core → HA七平台setup → 平台类 → EpsonEntity（身份、DeviceInfo）
HA实体读取 → 快照property（没有网络请求）
HA实体动作 → 语义API → 成功后共享commit或本地假定状态
                        ↑ RGB完整操作归coordinator；对焦闭环归API
verification-harness → 生产平台（离线替身+独立HTTP、真实HA ST）
```

图依据：`custom_components/epson_ef/__init__.py:302`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/number.py:289`、`tests/unit/test_entity_behaviors.py:20`、`tests/system/test_lifecycle.py:239`。

## 上游依赖（Inbound / 谁依赖我）

|调用方|交互方式|契约与证据|
|-|-|-|
|entry-core / HA配置项|平台转发与setup回调|从hass.data取得coordinator/base_id，装配实体；`custom_components/epson_ef/__init__.py:294`、`custom_components/epson_ef/__init__.py:302`、`custom_components/epson_ef/switch.py:29`|
|HA用户/自动化|宿主实体接口|读取属性、执行动作；所有本模块property无网络await；`custom_components/epson_ef/media_player.py:78`、`custom_components/epson_ef/select.py:82`|
|verification-harness|离线替身+独立HTTP、真实HA服务/状态机|35实体标识、全平台动作和持久化恢复有断言；不是全部硬件行为保证；`tests/unit/test_state_and_entities.py:349`、`tests/unit/test_entity_behaviors.py:20`、`tests/system/test_lifecycle.py:239`、`tests/system/test_lifecycle.py:434`|

## 下游依赖（Outbound / 我依赖谁）

|被依赖方|依赖目的/机制|强弱边界与证据|
|-|-|-|
|state-coordinator|快照、commit、仅缺失restore、刷新、RGB完整操作|运行强依赖；缺可选字段可以未知；`custom_components/epson_ef/number.py:95`、`custom_components/epson_ef/number.py:289`、`custom_components/epson_ef/coordinator.py:86`|
|pjctl-transport|具体语义API、API异常|写操作依赖设备；EpsonApiError转HomeAssistantError；非API异常不统一转换；`custom_components/epson_ef/button.py:51`、`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/select.py:82`|
|HA实体/恢复基础设施|CoordinatorEntity、平台基类、RestoreEntity|框架强依赖；历史记录可缺失，各类恢复校验不同；`custom_components/epson_ef/entity.py:5`、`custom_components/epson_ef/media_player.py:68`、`custom_components/epson_ef/number.py:81`|
|const/翻译|具名目录、稳定键、范围、选项|目录键与三份语言资源联动；`custom_components/epson_ef/select.py:49`、`custom_components/epson_ef/const.py:17`、`tests/unit/test_const_contract.py:59`|

## 防腐层与协议转换（Anti-Corruption Layer）

本模块是HA平台适配，不是独立DDD上下文：原始字符串映射为开关/选项/数值，距离毫米转米，原值通过属性保留；命令编码留API。证据：`custom_components/epson_ef/switch.py:77`、`custom_components/epson_ef/select.py:71`、`custom_components/epson_ef/sensor.py:86`、`custom_components/epson_ef/button.py:53`。

可读写成功后commit，氛围/图案成功后只改本地恢复属性；失败不发布成功值。电源确认未成功时先刷新再抛错；45s仅确认内部预算。数值恢复只做float转换，不可称已校验有限值/范围。证据：`custom_components/epson_ef/switch.py:87`、`custom_components/epson_ef/switch.py:137`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/number.py:81`、`custom_components/epson_ef/number.py:322`。

## 边界变更记录

|日期|本次重生成确认的范围|代码证据|关联工件|
|-|-|-|-|
|2026-12-12|保留8文件/35实体；补全确认失败、对焦未收敛和分类型恢复；把真实HA ST纳入验证依赖|`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/number.py:226`、`tests/system/test_lifecycle.py:434`|[模块设计](module_design.md)、[风险](risk.md)、[功能树](function_tree.yml)|

日期是文档重生成时间，不是原始设计决策日；作者自检不等于独立评审或本轮测试执行。

## 全局功能树合并映射

保留既有9个业务功能ID与挂钩；与[全局功能树](../../architecture_views/function_tree.yml)及本模块global_function_refs对应。新失败/恢复细节挂在原function的constraint/point下，不增加业务function。

|模块功能ID|全局功能ID|处理|
|-|-|-|
|EP-01|G-EP-01|统一实体身份，独立保留|
|EP-02|G-EP-02|状态投影，独立保留|
|EP-03|G-EP-03|电源动作，补确认失败约束|
|EP-04|G-EP-04|媒体/静音，补本地布尔恢复约束|
|EP-05|G-EP-05|可读设置，补仅缺失恢复及float边界|
|EP-06|G-FOCUS|跨平台/API定位旅程，补未收敛失败|
|EP-07|G-COLOR-GAIN|跨平台/协调器RGB旅程|
|EP-08|G-EP-08|氛围/图案，补各类恢复校验|
|EP-09|G-REMOTE-ACTIONS|跨平台/API语义动作|
