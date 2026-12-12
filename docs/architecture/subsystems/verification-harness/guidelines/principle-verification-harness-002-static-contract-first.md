---
project: ha-epson-ef-projector
type: development-principle
id: principle-verification-harness-002
description: "具名目录按键、不可变性、关键词构造、选项和翻译验证。协议判据与实体/HA行为共同检查对外效果，旧位置元组宽度不是当前扩展约束。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
principle_scope: module
principle_category: 验证治理
---

# 以声明语义、独立协议和装配行为联合守护契约

## 原则详细描述

目录的稳定契约是具名字段与对外语义；冻结性、关键词构造、键唯一、三份翻译和选项映射均有断言，协议参考测试再核对独立命令和值域，装配断言守护35个标识。证据：`tests/unit/test_const_contract.py:36`、`tests/unit/test_protocol_reference.py:39`、`tests/unit/test_state_and_entities.py:349`。

## 为什么要这样

测试源码注释记录了历史位置行扩宽破坏解包、令实体不可用的问题。现行冻结dataclass改为字段消费；仅检查长度或生产源码字符串无法验证错误命令及状态发布。独立wire与真实HA服务补充行为判据。证据：`tests/unit/test_const_contract.py:1`、`tests/unit/test_protocol_reference.py:86`、`tests/system/test_lifecycle.py:239`。

## 适用范围

声明目录、翻译、协议编码和实体装配变更，消费方覆盖生产平台及本模块测试。目录登记入口见 `tests/unit/test_const_contract.py:27`。

## 规则

- 新表同步TABLE_SOURCES，声明项同步翻译和稳定选项；`tests/unit/test_const_contract.py:27`、`tests/unit/test_const_contract.py:59`、`tests/unit/test_const_contract.py:77`。
- 独立golden保留App/设备来源和适用条件，禁止直接由生产常量再生；`tests/fixtures/pjctl_contract.json:24`。
- 验证35实体unique_id、实际载荷和写失败不发布；`tests/unit/test_state_and_entities.py:349`、`tests/unit/test_protocol_reference.py:102`、`tests/unit/test_entity_behaviors.py:51`。

## 反模式 / 禁止项

只恢复元组宽度、只比较目录长度或只匹配源码字符串就宣称行为正确；把模型接受写入当真机物理效果。边界依据：`tests/unit/test_const_contract.py:1`、`tests/fixtures/pjctl_contract.json:25`。

## 修改检查清单

- [ ] 检查冻结/具名/翻译/映射断言与独立wire判据；`tests/unit/test_const_contract.py:44`、`tests/unit/test_protocol_reference.py:39`。
- [ ] 检查标识、失败状态和HA路由；`tests/unit/test_state_and_entities.py:349`、`tests/system/test_lifecycle.py:239`。
