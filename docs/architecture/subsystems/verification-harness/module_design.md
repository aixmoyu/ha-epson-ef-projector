---
project: ha-epson-ef-projector
type: module-design
description: "离线测试与真实 HA ST 复用生产逻辑，并由独立冻结契约、状态模型和真实本机 HTTP 提供反向判据。本文描述加载边界、数据/故障模型、CI 证据门禁及设备工具契约，不把模拟状态或门禁配置当作现场通过记录。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 模块设计：verification-harness

## 模块定位与核心职责

把生产协议、状态和 HA 接入行为转为离线及真实框架断言，维护独立设备模型、质量门禁和人工工具。生产运行不依赖此模块；验证使用生产客户端和独立服务器两端，避免只按生产声明自证。证据：`tests/unit/test_protocol_reference.py:10`、`tests/support/projector.py:1`、`tests/system/conftest.py:65`、`tools/verify_full.py:21`。

## 内部架构与分层设计

测试统一位于tests：unit为离线UT/组件测试，system为真实HA验收，support存放可执行模型，fixtures存放冻结JSON数据。根pytest.ini默认仅收集unit并忽略system；system专属conftest及helpers不进入UT进程。证据：`pytest.ini:3`、`tests/system/pytest.ini:1`、`tests/system/helpers.py:5`、`tests/support/projector.py:20`。

```text
unittest / pytest → UT 装载器 → 生产 API / 协调器 / 实体 / helper
                         ├→ 假响应与 HA 接口替身
                         └→ 真实 aiohttp → 独立 PjctlServer → Projector / 冻结契约
独立 ST pytest 进程 → 真实 HA → 完整集成 → 同一独立服务器
CI → lint / UT / 9项变异；双HA中 UT与ST覆盖率分采 → 合并 → JSON / 总指标 / 上传
人工 CLI → 生产 API → 真机；JSON / 退出码
```

依赖图依据：`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_entity_behaviors.py:21`、`tests/system/conftest.py:1`、`tests/support/projector.py:288`、`.github/workflows/tests.yml:18`。

|组件|范围|证据|
|-|-|-|
|test_api / const_contract|精确请求分支、不可变/关键词构造、翻译和稳定选项|`tests/unit/test_api.py:121`、`tests/unit/test_const_contract.py:36`|
|state_and_entities / entity_behaviors|生产模块配 HA 替身，35标识、写入/失败/恢复；后者使用独立真实HTTP|`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_state_and_entities.py:349`、`tests/unit/test_entity_behaviors.py:21`|
|review_fixes / coordinator_conditions / regressions / diagnostics|取消、并发、worker条件、身份/配置、退役/管理服务与导出委托|`tests/unit/test_review_fixes.py:27`、`tests/unit/test_coordinator_conditions.py:58`、`tests/unit/test_regressions.py:249`、`tests/unit/test_diagnostics.py:12`|
|protocol_reference / tests/support|独立命令判据、真实HTTP/Digest、响应样本、运动/延迟/丢ACK模型|`tests/unit/test_protocol_reference.py:21`、`tests/unit/test_protocol_reference.py:56`、`tests/support/projector.py:54`|
|tests/system|真实HA配置、注册表/存储、实体服务、权限/诊断和生命周期|`tests/system/conftest.py:65`、`tests/system/test_config_flow.py:16`、`tests/system/test_identity.py:14`、`tests/system/test_lifecycle.py:31`|
|static / verification_tool / tools|名字检查、设备脚本行为断言、手工诊断与smoke、定向变异|`tests/unit/test_static.py:13`、`tests/unit/test_verification_tool.py:17`、`tools/check_mutations.py:19`|

静态 AST 规模是 11 个 UT 文件 / 209 个 test_ 方法定义、3 个 ST 文件 / 23 个 test_ 函数定义；subTest 不另计，数字不是运行收集数、覆盖率或通过数。统计范围为 `tests/unit/test_*.py` 与 `tests/system/test_*.py`，定义示例见 `tests/unit/test_entity_behaviors.py:61`、`tests/system/test_lifecycle.py:31`。

## 核心领域模型与状态机

### 实体关系

```text
冻结 pjctl_contract.json → Projector(settings / RGB / 电源 / 对焦 / 时序)
                                  ↑ execute / advance
PjctlServer → model + 共享命令锁 + requests + Fault列表
FakeSession → FakeResponse队列 + calls
HA ST fixture → 真HA ConfigEntry / registry / Store + PjctlServer
工具 verify → checks列表 + original_state → report(passed, checks)
```

这属于验证对象关系，没有本模块自管关系型数据库。参考来源为 `tests/support/projector.py:21`、`tests/support/projector.py:44`、`tests/support/projector.py:54`、`tests/support/projector.py:288`、`tests/unit/test_api.py:39`、`tools/verify_full.py:55`。

### 状态机

|触发与条件|动作|结果/裁决|证据|
|-|-|-|-|
|HTTP非POST或路径不符；认证不符|返回400；或401挑战|不会执行设备模型|`tests/support/projector.py:318`|
|通过认证的请求|取得共享锁，解析并记录请求|故障注入在执行前匹配；特定故障可在执行后断连接|`tests/support/projector.py:329`|
|模型execute|先advance；核对token、命令和值域|resultCode 0/1/2，未知命令交给服务器转400|`tests/support/projector.py:107`、`tests/support/projector.py:114`|
|电源键/自动对焦通知|按场景安排延迟生效；立即ACK|ACK与作用分离，notify_effects可关闭作用|`tests/support/projector.py:137`|
|读取/时间推进|advance更新到期电源/对焦及连续电机位置|时序为可注入模型，不是认证物理仿真|`tests/support/projector.py:86`、`tests/fixtures/pjctl_contract.json:25`|
|smoke观测初态成功|确保on、读/写检查、off/on回环|finally尝试恢复初始电源；失败记检查项并close|`tools/verify_full.py:63`、`tools/verify_full.py:108`|

## 关键工作流与算法实现

1. UT 精确分支：注入 FakeSession/FakeResponse 或事件，执行生产逻辑，核对请求/状态/错误。HA 替身加载器编译原模块，身份测试只提取四个 helper，不能单独证明完整 HA 装配。证据：`tests/unit/test_api.py:63`、`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_review_fixes.py:344`。
2. 独立协议：读取冻结契约→启动127.0.0.1随机端口服务器→真实生产客户端认证/POST→独立模型检查命令/token和值域→核对状态/错误/样本。模型不从生产声明生成；App 来源、域值补充和模型局限按 provenance 区分。证据：`tests/support/projector.py:21`、`tests/support/projector.py:361`、`tests/unit/test_protocol_reference.py:39`、`tests/fixtures/pjctl_contract.json:24`。
3. 真实HA：匹配官方或社区夹具→允许本地自定义集成→创建真实配置项→HA setup→等待后台读取→经HA服务和注册表断言→卸载。包含forward失败、首刷新异常/取消、权限/响应事件、重连、存储序列化后恢复；不是完整HA进程重启或真机测试。证据：`tests/system/helpers.py:5`、`tests/system/conftest.py:65`、`tests/system/test_lifecycle.py:81`、`tests/system/test_lifecycle.py:162`、`tests/system/test_lifecycle.py:339`、`tests/system/test_lifecycle.py:434`。
4. CI：test job完整lint→UT→9项变异；system job按双HA矩阵分进程运行UT/ST，避免sys.modules替身污染，显式合并并保留原始覆盖率数据。先JSON后门禁，始终尝试上传已有证据。证据：`.github/workflows/tests.yml:18`、`.github/workflows/tests.yml:31`、`.github/workflows/tests.yml:48`、`.github/workflows/tests.yml:56`。
5. 变异：临时副本逐项改写→指定文件unittest→必须返回1且stderr含FAIL与Ran才记检出→恢复副本源码；导入失败和60秒超时不算检出。9项是定向哨兵，不是全项目变异率。证据：`tools/check_mutations.py:19`、`tools/check_mutations.py:77`、`tools/check_mutations.py:118`。
6. 真机工具：diagnose默认只读且遇timeout/unavailable停批；显式toggle才添加盲26。verify先观察电源才决定切换、要求确认、模式未知不写0；finally尽力恢复初态。JSON结果驱动0/1退出，NOTIFY ACK不证明画面/动作完成。证据：`tools/diagnose_state.py:43`、`tools/verify_full.py:31`、`tools/verify_full.py:44`、`tools/verify_full.py:83`、`tools/verify_full.py:108`、`tools/verify_full.py:124`。

## 设计模式

|方式|解决问题与取舍|证据|
|-|-|-|
|伪包/AST适配|低成本运行真实逻辑；替身仍可能与框架漂移，所以增加独立真实HA路径|`tests/unit/test_api.py:22`、`tests/unit/test_state_and_entities.py:112`、`tests/system/conftest.py:1`|
|独立golden＋状态模型|生产常量拼错可被独立判据检出；模型时序和样本覆盖有限|`tests/support/projector.py:1`、`tests/fixtures/pjctl_contract.json:24`、`tests/unit/test_protocol_reference.py:39`|
|故障注入/虚拟时钟|控制迟到、错误、丢ACK与电机推进；不推导现场概率|`tests/support/projector.py:29`、`tests/support/projector.py:44`、`tests/unit/test_protocol_reference.py:270`|
|分进程采集/显式证据合并|替身UT与真实HA互不污染，保留各自原始证据；指标仍只覆盖声明目录|`.github/workflows/tests.yml:48`、`.coveragerc:3`|

## 数据设计

### 核心数据模型

Projector持有settings、RGB、ambient、电源、对焦和pending动作；Fault按command匹配code/status/raw_body/block/drop_after_apply，entered供时序协同；PjctlServer持有模型、共享锁、requests/faults和认证计数。FakeSession持有预设响应队列与calls。证据：`tests/support/projector.py:44`、`tests/support/projector.py:57`、`tests/support/projector.py:291`、`tests/unit/test_api.py:68`。

### 存储与持久化

契约和HB71样本是仓库JSON；ST依赖HA测试存储I/O，恢复测试真实Store序列化后重建RestoreStateData，但未启动第二个HA进程。CI保存coverage.json、coverage-ut、coverage-st、.coverage；模型场景默认在内存。不存在本模块数据库DDL。证据：`tests/support/projector.py:21`、`tests/system/test_lifecycle.py:434`、`.github/workflows/tests.yml:66`。

### 缓存策略

无独立产品缓存层。UT伪包保存在进程全局sys.modules，多处bootstrap仍存在；ST必须另起进程。HTTP认证缓存是被测生产行为，不能把FakeSession队列或模型状态当设备缓存契约。证据：`tests/unit/test_api.py:24`、`tests/unit/test_const_contract.py:20`、`tools/verify_full.py:24`、`tests/system/conftest.py:3`、`tests/unit/test_protocol_reference.py:65`。

## 接口契约

### 外部接口

|入口|输入/输出|边界与证据|
|-|-|-|
|UT|`python -m unittest discover -s tests/unit -t . -v`，runner报告|无需HA；允许本机真实HTTP；`.github/workflows/tests.yml:20`、`tests/unit/test_protocol_reference.py:56`|
|ST|`python -m pytest -c tests/system/pytest.ini tests/system/ -q`|匹配HA依赖，独立进程；`.github/workflows/tests.yml:47`、`tests/system/pytest.ini:1`|
|lint|`ruff check custom_components tests tools --select F,E9`|不等于完整风格或类型门禁；`.github/workflows/tests.yml:18`|
|变异CLI|`python tools/check_mutations.py [--python <解释器>]`→JSON/0或1|全部检出才0；`tools/check_mutations.py:143`|
|diagnose CLI|`[host] [--port 8080] [--toggle-power]`，无host取EPSON_HOST|默认只读；JSON/0或1；`tools/diagnose_state.py:58`、`tools/diagnose_state.py:64`|
|verify CLI|`[host] [--port 8080] [--standby-wait 15] [--power-timeout 45]`|有真实写入、恢复尝试；timeout须正、standby-wait非负；`tools/verify_full.py:124`、`tools/verify_full.py:133`|
|参考HTTP|实际POST /api/pjctl，Digest，id/size/params|测试服务器，非生产外部API；未知URI/命令400、挑战401；`tests/support/projector.py:318`|

### 内部接口

下表按当前签名核对；测试工具内部接口不是集成对外兼容承诺。

|接口|签名/结果|证据|
|-|-|-|
|FakeResponse / FakeSession|FakeResponse(status=200,payload=None,headers=None,error=None)，async上下文/json(content_type=None)，text()；FakeSession(responses).post(url,**kwargs)回放并记calls|`tests/unit/test_api.py:42`、`tests/unit/test_api.py:68`|
|UT装载器|_load(filename,**symbols)、_make_coordinator()；_identity_functions(hass,storage,entities=(),devices=(),fail_migration=False)；_flow_module(ns,api)|`tests/unit/test_state_and_entities.py:112`、`tests/unit/test_state_and_entities.py:189`、`tests/unit/test_review_fixes.py:306`、`tests/unit/test_review_fixes.py:523`|
|VirtualClock|__init__()、now()、async sleep(seconds)推进虚拟时间并让出事件循环|`tests/support/projector.py:29`|
|Fault|command必填；code=None,status=200,raw_body=None,block=None,entered=Event(),drop_after_apply=False|`tests/support/projector.py:44`|
|Projector|__init__(*,clock=None,serial="AUDIT-SERIAL",awake=True)；advance()；result(code=0,response="")；execute(command,size,params)→响应字典或异常|`tests/support/projector.py:57`、`tests/support/projector.py:86`、`tests/support/projector.py:107`、`tests/support/projector.py:114`|
|PjctlServer|__init__(model=None)；authorized(request)→bool；async handle(request)；async __aenter__()→self；async __aexit__(*args)清理runner|`tests/support/projector.py:291`、`tests/support/projector.py:300`、`tests/support/projector.py:318`、`tests/support/projector.py:361`|
|diagnose|async attempt(api,command,params=None,*,timeout=6)→结构化状态；async async_main(args)→0/1；main()解析参数|`tools/diagnose_state.py:21`、`tools/diagnose_state.py:40`、`tools/diagnose_state.py:64`|
|verify|load_api()；async safe_probe(api,*,attempts=3,delay=1)；async ensure_state(api,target,*,timeout=45)；async verify(api,*,standby_wait=15,power_timeout=45)→report；async async_main(args)→0/1；main()|`tools/verify_full.py:21`、`tools/verify_full.py:31`、`tools/verify_full.py:44`、`tools/verify_full.py:55`、`tools/verify_full.py:124`、`tools/verify_full.py:133`|
|变异|check(python=sys.executable,*,timeout=60)→结果列表；main()→退出码|`tools/check_mutations.py:77`、`tools/check_mutations.py:143`|

### 配置接口

|配置|值/契约|证据|
|-|-|-|
|开发依赖|6项未锁版本依赖|`requirements-dev.txt:1`|
|ST矩阵|Python3.12/HA2024.12.0、Python3.14/HA2026.12.2；后者依赖注释要求Python≥3.14.2|`.github/workflows/tests.yml:31`、`requirements-st-current.txt:1`|
|覆盖率|branch=True，source=custom_components/epson_ef，fail_under=95|`.coveragerc:1`|
|门禁语义|语句＋分支机会合并后的报告总指标≥95%，不是单独分支≥95%；先JSON，后report|`.coveragerc:2`、`.coveragerc:9`、`.github/workflows/tests.yml:56`|
|超时|test/system job各20分钟，ST单例60秒，变异每项默认60秒|`.github/workflows/tests.yml:10`、`.github/workflows/tests.yml:27`、`tests/system/pytest.ini:4`、`tools/check_mutations.py:77`|
|静态枚举|71配置/27通知/空结果码桶；无Python运行时消费者|`tools/enum_map.json:2`、`tools/enum_map.json:104`|

### 错误码与异常定义

|来源|表达|语义/边界|证据|
|-|-|-|-|
|模型/HTTP|resultCode0/1/2，HTTP400/401|协议成功、失败、超时及URI/认证分支；不代表物理完成|`tests/support/projector.py:107`、`tests/support/projector.py:159`、`tests/support/projector.py:318`|
|假会话|响应耗尽AssertionError；预设error|夹具输入失败，不是设备返回|`tests/unit/test_api.py:48`、`tests/unit/test_api.py:72`|
|静态测试|缺pyflakes→skip|报告跳过，CI安装依赖|`tests/unit/test_static.py:13`、`requirements-dev.txt:5`|
|变异|detected=False；最终1|非FAIL断言/导入错误/超时不计检出；匹配不唯一抛RuntimeError|`tools/check_mutations.py:94`、`tools/check_mutations.py:118`、`tools/check_mutations.py:149`|
|工具|diagnose状态success/timeout/unavailable/command_failed/error；verify checks含passed|正常报告失败退出1；无法初始化/未捕获错误也可能直接异常退出；不得冒充成功|`tools/diagnose_state.py:21`、`tools/diagnose_state.py:59`、`tools/verify_full.py:106`、`tools/verify_full.py:130`|
|覆盖率/证据|先JSON，再阈值report；always上传已存在文件|UT/ST前置步骤失败时可能缺部分数据，不能凭上传配置宣称全量证据存在|`.github/workflows/tests.yml:48`、`.github/workflows/tests.yml:56`、`.github/workflows/tests.yml:60`|

## 开发指南

### 洞察

真实HTTP、真实HA、真实硬件是三种独立证据。209/23是方法/函数静态存量，95是合并报告总指标，9是定向哨兵数；不得互换成“全覆盖”或现场通过。依据：`tests/unit/test_protocol_reference.py:56`、`tests/system/conftest.py:41`、`.coveragerc:9`、`tools/check_mutations.py:19`。

### 扩展指南

新增目录项同步TABLE_SOURCES/翻译与装配；新增协议在独立契约中保留来源，不从生产定义生成oracle；新增HA行为用独立ST进程；新增哨兵需使真实行为断言检出。证据：`tests/unit/test_const_contract.py:27`、`tests/fixtures/pjctl_contract.json:24`、`tests/system/conftest.py:3`、`tools/check_mutations.py:118`。

### 风格与约定

异步交错用Event/可注入时钟表达；工具显式主机/端口，未知状态不转off；CLI输出与退出码同步。证据：`tests/support/projector.py:29`、`tests/support/projector.py:44`、`tools/verify_full.py:31`、`tools/verify_full.py:130`。

### 设计哲学

保留轻量UT的精确分支与真实HA的框架契约；独立模型提供反向判据，现场物理行为仍需独立观察。bootstrap重复是现状，不升级为长期架构推荐。证据：`tests/unit/test_api.py:24`、`tests/unit/test_const_contract.py:20`、`tests/system/conftest.py:1`、`tests/fixtures/pjctl_contract.json:25`。

### 修改检查清单

- [ ] 更新声明/翻译、独立命令判据与35实体标识：`tests/unit/test_const_contract.py:59`、`tests/unit/test_protocol_reference.py:39`、`tests/unit/test_state_and_entities.py:349`。
- [ ] UT/ST分进程、双HA与完整lint/变异配置仍对应当前源码：`.github/workflows/tests.yml:18`、`.github/workflows/tests.yml:31`、`.github/workflows/tests.yml:48`。
- [ ] 检查覆盖率总指标与先保存JSON/保留原始数据：`.coveragerc:9`、`.github/workflows/tests.yml:56`。
- [ ] 工具未知状态、模式读取失败、恢复失败及退出码有行为断言：`tests/unit/test_verification_tool.py:18`、`tests/unit/test_verification_tool.py:53`、`tests/unit/test_verification_tool.py:67`。

Gap Backfill已覆盖模板的模型/状态、流程、数据、接口、异常和维护节；测试与设备结果以实际记录为准，独立评审状态见元数据。[待确认: 目标硬件在故障/机械停止等现场条件下是否符合模型场景]，场景局限见 `tests/fixtures/pjctl_contract.json:25`。

<!-- 2026-12-12 事实修正：固定ST插件加载顺序，避免仅靠entry point发现顺序。 -->

ST启动通过矩阵的`plugin`值显式优先加载HA测试插件，最低版本使用`homeassistant`入口，当前版本使用`pytest_homeassistant`入口；避免respx先导入httpx而使HA别名初始化失败。证据：`.github/workflows/tests.yml:35`、`.github/workflows/tests.yml:39`、`.github/workflows/tests.yml:51`。
