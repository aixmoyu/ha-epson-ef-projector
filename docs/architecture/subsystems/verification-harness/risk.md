---
project: ha-epson-ef-projector
type: risk
description: "登记验证模块的替身/模型边界、复现性、覆盖率证据与人工工具残余风险。既有同步TCP探测、未知状态当off、模式兜底写0和无失败退出契约已不属于当前实现，风险按现有代码重新限定。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块架构风险分析

全局运行故障见[全局风险](../../architecture_views/risk.md)。概率、RTO/RPO和现场性能没有测量；以下优先级是静态维护建议。真实HA ST定义不等于本轮已执行或真实硬件通过，边界见 `tests/system/conftest.py:1`、`tests/fixtures/pjctl_contract.json:25`。

## 模块内稳定性与并发风险

|ID / 优先级|场景/影响|当前缓解|剩余边界/建议与证据|
|-|-|-|-|
|VH-R01 / P2|HA接口/调度变化导致UT替身通过但宿主不同|真实HA双版本ST和35实体/生命周期断言|矩阵以外版本、用户宿主和硬件仍未覆盖；按支持范围维护；`.github/workflows/tests.yml:31`、`tests/system/test_lifecycle.py:31`|
|VH-R02 / P2|多个bootstrap共用sys.modules造成导入顺序耦合|大多先检查注册；UT/ST分进程|UT内部仍有重复，扩展时检查污染；`tests/unit/test_api.py:24`、`tests/unit/test_const_contract.py:20`、`.github/workflows/tests.yml:48`|

## 跨模块依赖风险

|ID|方向|失效场景|保障与建议|证据|
|-|-|-|-|-|
|VH-R03|验证→生产/独立模型|错误oracle或场景假设使双方一致但现场不符|模型不导入生产；App/设备来源和限制留在provenance，样本只覆盖具体条件；不得自动从生产再生golden|`tests/support/projector.py:1`、`tests/fixtures/pjctl_contract.json:24`、`tests/unit/test_protocol_reference.py:22`|
|VH-R04|CI→依赖/action|开发包、解释器补丁或action分支漂移|ST关键版本有匹配清单，但没有完整传递锁；按维护需要固定并验证|`requirements-dev.txt:1`、`requirements-st-min.txt:2`、`requirements-st-current.txt:2`、`.github/workflows/tests.yml:15`、`.github/workflows/hacs.yml:16`|

## 模块内性能瓶颈风险

|ID|位置/配置|影响与当前边界|建议/证据|
|-|-|-|-|
|VH-R05|CI与定向变异的总耗时|旧工具同步TCP探测已移除；当前test/system各20分钟、9项变异各默认60秒，繁忙环境可超预算|实际耗时未知；按运行证据评估，不能把超时冒充检出；`.github/workflows/tests.yml:10`、`.github/workflows/tests.yml:27`、`tools/check_mutations.py:77`、`tools/verify_full.py:31`|
|VH-R06|异步事件测试短预算、ST单例60秒|测试调度与虚拟时钟不能证明真机时限|失败先判断调度/基础设施，现场时序另验；`tests/unit/test_review_fixes.py:134`、`tests/support/projector.py:29`、`tests/system/pytest.ini:4`|

## 模块内数据一致性风险

|ID / 状态|场景|当前保障|残余边界/建议与证据|
|-|-|-|-|
|VH-R07 / 旧降级已修正|safe_probe耗尽曾返回off导致盲切换|现三次错误后抛出，ensure_state要求成功观察和状态确认|后续现场状态仍可能变化；不得将模型观察当持续锁定真机；`tools/verify_full.py:31`、`tools/verify_full.py:44`、`tests/unit/test_verification_tool.py:18`|
|VH-R08 / 仍有残余|smoke改变电源/页面和模式|模式未知不写0；同值写入读回；finally尝试恢复初始电源并记失败|网络不可达不能保证恢复，HOME前页面不恢复；初态未知时不猜测；`tools/verify_full.py:77`、`tools/verify_full.py:83`、`tools/verify_full.py:108`|

正常验证路径：执行→断言或结构化checks→runner/退出码；异常路径：超时/协议错误→失败报告或异常，不能转为成功。覆盖率先采UT/ST再显式合并、保存JSON、report阈值；前置步骤失败可能没有齐全数据，即使always上传也不能生成缺失证据。证据：`tools/diagnose_state.py:59`、`tools/verify_full.py:106`、`.github/workflows/tests.yml:48`、`.github/workflows/tests.yml:56`。

## 模块可用性风险

|ID|故障域|恢复与边界|RTO/RPO|证据|
|-|-|-|-|-|
|VH-R09|依赖或基础设施|缺pyflakes会skip；CI安装依赖；变异导入错误/挂起均不记检出|无测量|`tests/unit/test_static.py:13`、`requirements-dev.txt:5`、`tools/check_mutations.py:118`|
|VH-R10|人工真机工具|必须显式host/EPSON_HOST且网络可达；diagnose默认只读、toggle显式启用；JSON/非零失败出口|无测量；恢复仅尽力|`tools/diagnose_state.py:43`、`tools/diagnose_state.py:64`、`tools/verify_full.py:108`、`tools/verify_full.py:130`|

## 模块内技术债务

|区域|债务/限制|建议与证据|
|-|-|-|
|指标边界|启用branch采集但95%是语句与分支机会合并总度，9项是定向哨兵，不是单独分支95%或全面变异率|按指标原义报告；`.coveragerc:2`、`.coveragerc:9`、`tools/check_mutations.py:19`|
|物理边界|App/设备样本＋注入运动/时序不是认证仿真，真实HA另一端仍是模拟投影仪|新增现场数据标出处与适用条件；`tests/fixtures/pjctl_contract.json:24`、`tests/system/conftest.py:41`|
|枚举资料|71配置/27通知静态映射没有运行时消费者，不能证明能力|保留参考定位；`tools/enum_map.json:2`、`tools/enum_map.json:104`、`tools/verify_full.py:21`|
|工具结果|有JSON和0/1失败契约，仍可能初始化或未捕获异常直接退出|消费者同时处理非零与缺JSON，不能把缺结果视为成功；`tools/verify_full.py:124`、`tools/verify_full.py:133`、`tools/diagnose_state.py:40`|

测试入口、运行结果与独立评审状态分别核对；不保留“CI不安装HA、不lint tools”等已被当前配置推翻的风险描述。
