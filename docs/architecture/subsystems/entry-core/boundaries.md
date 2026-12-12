---
project: ha-epson-ef-projector
type: boundaries
description: "装配根拥有配置项身份、注册表迁移及 API/协调器生命周期，配置流、管理员服务与诊断适配 HA。异常和取消清理覆盖明确的 setup 保护区，不构成身份存储、注册表或遗留删除的事务回滚。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块边界：entry-core

## 模块范围

|维度|本模块负责|其他模块负责|证据|
|-|-|-|-|
|接入与支持|user/reconfigure/options、v1→v2、服务注册/注销、诊断导出|HTTP/Digest与固件动作归pjctl-transport|`custom_components/epson_ef/config_flow.py:25`、`custom_components/epson_ef/__init__.py:70`、`custom_components/epson_ef/services.py:47`、`custom_components/epson_ef/diagnostics.py:22`|
|身份与迁移|Store身份、按地址/serial去重、实体/设备标识迁移、定向退役清理|实体消费base_id，状态快照归协调器|`custom_components/epson_ef/__init__.py:37`、`custom_components/epson_ef/__init__.py:81`、`custom_components/epson_ef/__init__.py:129`、`custom_components/epson_ef/__init__.py:179`|
|资源生命周期|创建API/协调器、首刷新、转发七平台、setup补偿及卸载|平台动作/机械停止和设备协议细节不在入口实现|`custom_components/epson_ef/__init__.py:25`、`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/__init__.py:329`|

## 上下游总览

```text
HA配置流 / 配置项管理 / 服务调用 / 诊断下载
                    ↓
entry-core：连接配置 + 稳定身份 + 装配/卸载 + 支持适配
  ├→ API：产品/序列号、键/原始请求、关闭
  ├→ 协调器：首刷新、状态种子、停止诊断
  ├→ 七平台：forward / unload
  └→ HA：Store、ConfigEntry、entity/device registry、管理员服务和事件/脱敏
```

图证据：`custom_components/epson_ef/__init__.py:274`、`custom_components/epson_ef/__init__.py:289`、`custom_components/epson_ef/__init__.py:302`、`custom_components/epson_ef/services.py:80`、`custom_components/epson_ef/diagnostics.py:30`。这些是同一宿主内的适配对象，不是独立网络服务或数据库事务边界。

## 上游依赖（Inbound / 谁依赖我）

|调用方|交互|契约与证据|
|-|-|-|
|HA配置项管理器|migrate/setup/unload与更新监听器|`custom_components/epson_ef/__init__.py:70`、`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/__init__.py:325`、`custom_components/epson_ef/__init__.py:329`|
|HA流程管理器|user/reconfigure/options|`custom_components/epson_ef/config_flow.py:37`、`custom_components/epson_ef/config_flow.py:80`、`custom_components/epson_ef/config_flow.py:148`|
|HA支持调用方|send_key/raw_request、诊断hook|管理员包装器处理用户身份；无user_id按现注释放行；`custom_components/epson_ef/services.py:15`、`custom_components/epson_ef/services.py:80`、`custom_components/epson_ef/diagnostics.py:22`|
|七个平台|读取本配置项hass.data中的共享对象|不是各平台独立创建API；`custom_components/epson_ef/__init__.py:294`、`custom_components/epson_ef/select.py:25`|

## 下游依赖（Outbound / 我依赖谁）

|被调用方|目的/边界|强弱与证据|
|-|-|-|
|EpsonApi|产品/serial读取、键/任意命令、关闭|产品不可读阻止装配；首次serial可缺失，已有serial可在setup沿用；`custom_components/epson_ef/__init__.py:97`、`custom_components/epson_ef/__init__.py:277`、`custom_components/epson_ef/services.py:62`|
|协调器/平台|首刷新和对象装配/释放|受保护区失败先卸平台（若上下文已注册），再shutdown/close；正常unload失败保留活资源；`custom_components/epson_ef/__init__.py:290`、`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:329`|
|HA Store/ConfigEntry/registry|身份与标识持久化、迁移/删除|顺序更新非原子；冲突阻止新Store身份，但此前成功项不回滚；`custom_components/epson_ef/__init__.py:109`、`custom_components/epson_ef/__init__.py:129`|
|HA权限、总线和脱敏|管理员入口、raw响应事件、诊断键名脱敏|授权不验证命令安全；事件无请求关联/脱敏承诺；`custom_components/epson_ef/services.py:64`、`custom_components/epson_ef/services.py:80`、`custom_components/epson_ef/diagnostics.py:15`|

## 防腐层与协议转换

配置流把连接参数映射为产品可达性和serial身份门控；状态协议不在本模块重写。send_key把名称或数字字符串转为keycode，raw直接转发字符串命令，目标按注册表所属已加载entry解析，并不限制实体域必须是media_player。证据：`custom_components/epson_ef/config_flow.py:42`、`custom_components/epson_ef/config_flow.py:97`、`custom_components/epson_ef/services.py:23`、`custom_components/epson_ef/services.py:56`。

诊断只读内存配置、快照和API属性，并调用HA helper对host/base_id/serial键脱敏，不发送固件请求；该规则不覆盖raw事件或任意字符串中嵌入的身份。证据：`custom_components/epson_ef/diagnostics.py:15`、`custom_components/epson_ef/diagnostics.py:26`、`custom_components/epson_ef/services.py:75`。

## 边界变更记录

|日期|变更|依据|关联产物|
|-|-|-|-|
|2026-12-12|重建setup异常/取消补偿、正常unload失败/多项服务分支；精确区分身份迁移和资源清理|`custom_components/epson_ef/__init__.py:276`、`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:329`|[设计](module_design.md)、[树](function_tree.yml)、[风险](risk.md)|

真实HA双版本ST已定义，包括forward失败、取消、unload失败、身份冲突重试与多项服务；本轮没有执行这些测试，模拟设备也不等于真机。证据：`.github/workflows/tests.yml:31`、`tests/system/test_lifecycle.py:162`、`tests/system/test_lifecycle.py:188`、`tests/system/test_lifecycle.py:339`、`tests/system/test_lifecycle.py:383`、`tests/system/test_identity.py:56`、`tests/system/conftest.py:41`。

## 全局功能树合并映射

原8个function和全局挂钩保留；清理与身份分支通过function_point/constraint细化，待全局合并同步细节。

|模块function|全局function|能力|
|-|-|-|
|EC-01|G-EC-01|配置投影仪连接|
|EC-02|G-EC-02|重配地址并核对身份|
|EC-03|G-EC-03|维护稳定身份与迁移|
|EC-04|G-EC-04|迁移历史配置和定向清理|
|EC-05|G-EC-05|加载/卸载及异常资源补偿|
|EC-06|G-EC-06|修改有效轮询间隔|
|EC-07|G-EC-07|管理员调试入口与响应事件|
|EC-08|G-EC-08|按键名脱敏诊断|
