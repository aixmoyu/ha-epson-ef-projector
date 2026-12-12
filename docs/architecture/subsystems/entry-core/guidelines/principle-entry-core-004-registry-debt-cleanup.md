---
project: ha-epson-ef-projector
type: development-principle
id: principle-entry-core-004
description: "退役表记录实体域与unique_id后缀，只清本项中base_id或当前地址前缀匹配的实体。历史替代过程不代表当前仍曝光旧实体，清理本身不可由setup资源补偿撤销。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
principle_scope: module
principle_category: 架构
---

# 按本配置项和明确标识清理退役实体

## 原则详细描述

入口按entity.domain和完整unique_id匹配声明表，组合base_id与当前host:port两类前缀，遍历本配置项实体后删除。历史说明包括sensor→select以及后续退役等多阶段，不应截取其中一步当当前功能。证据：`custom_components/epson_ef/__init__.py:188`、`custom_components/epson_ef/__init__.py:222`、`custom_components/epson_ef/__init__.py:253`。

## 为什么要这样

平台不再创建旧实体不会自动让HA注册表记录消失；显式清理避免孤儿实体，按本项范围及明确标识保护无关实体。registry查询参数的domain是实体域、platform是集成域，不能凭变量名反推相反语义。证据：`custom_components/epson_ef/__init__.py:182`、`custom_components/epson_ef/__init__.py:259`、`tests/unit/test_regressions.py:249`。

## 适用范围

平台/实体退役、历史配置升级和身份迁移后装配。清理在首刷新/平台forward之前，删除不是后段资源补偿可回滚的数据。证据：`custom_components/epson_ef/__init__.py:291`、`custom_components/epson_ef/__init__.py:305`。

## 规则

- 更新后缀/域与清理回归，不按显示名称或跨配置项扫描删除；`custom_components/epson_ef/__init__.py:222`、`custom_components/epson_ef/__init__.py:264`。
- 保留旧实体被推翻/退役的实测原因，不能恢复为当前曝光声明；`custom_components/epson_ef/__init__.py:195`、`custom_components/epson_ef/__init__.py:203`、`custom_components/epson_ef/__init__.py:216`。
- 身份迁移后使用实际base_id，兼容当前地址前缀；`custom_components/epson_ef/__init__.py:253`、`custom_components/epson_ef/__init__.py:280`。

## 反模式 / 禁止项

按显示名模糊删除、删除其他配置项、把历史sensor/选择器或未确认动作写成现存能力，或把删除称作可自动回滚。依据：`custom_components/epson_ef/__init__.py:188`、`custom_components/epson_ef/__init__.py:264`。

## 修改检查清单

- [ ] 本项新旧身份目标被删，无关项保留；`tests/unit/test_regressions.py:249`。
- [ ] 真实HA registry定向删除与现存实体保留；`tests/system/test_identity.py:117`。具体执行结果应查验对应测试记录。
