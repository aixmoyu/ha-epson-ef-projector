---
project: ha-epson-ef-projector
type: development-principle
id: principle-entry-core-003
description: "两个setup保护区处理异常和取消，后段先尝试卸平台，再停止诊断、关API并清上下文；正常unload失败保留活资源。协调器构造与清理自身失败仍有边界，资源补偿不是Store或注册表事务回滚。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
principle_scope: module
principle_category: 架构
---

# 按保护区与所有权清理配置项资源

## 原则详细描述

setup第一try保护产品/身份，BaseException关闭API；第二try保护退役清理、种状态、首刷新、上下文、forward、服务和监听注册。后段失败在嵌套finally中停止诊断、关闭API、移除本项，只有无其他项才注销服务。证据：`custom_components/epson_ef/__init__.py:276`、`custom_components/epson_ef/__init__.py:290`、`custom_components/epson_ef/__init__.py:305`。

## 为什么要这样

首刷新已可能创建后台诊断，取消也需要按所有权释放。多配置项共享服务，不能因一个配置项失败/卸载注销其他项入口；正常平台卸载False时仍有活实体，不能提前关客户端。证据：`custom_components/epson_ef/__init__.py:306`、`custom_components/epson_ef/__init__.py:318`、`custom_components/epson_ef/__init__.py:329`、`tests/system/test_lifecycle.py:188`。

## 适用范围

配置项setup/unload，不扩展为固件动作、注册表迁移、Store更新或删除的事务。协调器构造在第二try外；清理自身再次异常也没有全程完成保证。证据：`custom_components/epson_ef/__init__.py:113`、`custom_components/epson_ef/__init__.py:266`、`custom_components/epson_ef/__init__.py:289`、`custom_components/epson_ef/__init__.py:305`。

## 规则

- 明确两段保护区，异常/取消均保留清理入口；不把coordinator构造误画进try；`custom_components/epson_ef/__init__.py:276`、`custom_components/epson_ef/__init__.py:289`、`custom_components/epson_ef/__init__.py:290`。
- 后段若上下文已注册先尝试卸平台，finally关诊断/API；`custom_components/epson_ef/__init__.py:308`。
- 正常unload成功才pop/shutdown/close，False保留；末项才注销服务；`custom_components/epson_ef/__init__.py:329`。

## 反模式 / 禁止项

继续描述“forward无清理”；反过来宣称任意setup/构造/二次清理错误都完整回滚；把资源释放写成恢复旧Store/注册表或被删除实体。实际边界见 `custom_components/epson_ef/__init__.py:289`、`custom_components/epson_ef/__init__.py:305`。

## 修改检查清单

- [ ] 首刷新失败、forward失败、首探测取消有资源断言；`tests/system/test_lifecycle.py:162`、`tests/system/test_lifecycle.py:339`。
- [ ] 正常unload失败保留、多项服务保留和末项注销；`tests/system/test_lifecycle.py:31`、`tests/system/test_lifecycle.py:188`、`tests/system/test_lifecycle.py:383`。
