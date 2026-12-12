---
project: ha-epson-ef-projector
type: view
description: "用六条设备接入、控制、读取与清理旅程串联五个子系统。每条说明成功和失败结果，并追溯到四个架构视图与不同层次的验证入口。"
source_ref: v0.1.0
source_state: committed
source_fingerprint: ea229bf8a20d3d9bae3e9b3de5031dfb83a912647a93e2080887083d45134ca3
verification_status: generated-unreviewed
independent_review: skipped-by-user
---

# 场景视图

## 1. 核心场景

|ID|场景|触发者|参与子系统|
|-|-|-|-|
|SC-001|接入设备并保持稳定身份|配置/重配|entry-core、pjctl-transport、entity-platforms|
|SC-002|写设置并恢复最后已知状态|用户/自动化/加载|entity-platforms、state-coordinator、pjctl-transport|
|SC-003|轮询、慢读故障和重连|HA调度|state-coordinator、pjctl-transport|
|SC-004|开关机并确认结果|用户/自动化|entity-platforms、pjctl-transport、state-coordinator|
|SC-005|定位焦点并安全处理失败|数值服务|entity-platforms、pjctl-transport|
|SC-006|加载失败清理与卸载|HA生命周期|entry-core、state-coordinator、verification-harness|

入口依据：`custom_components/epson_ef/config_flow.py:37`、`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/__init__.py:305`。

## 2. 场景流程与异常边界

### 2.1 SC-001 接入设备并保持稳定身份

配置流验证产品，按地址及可得序列号去重。加载时读取Store身份，发现序列号后先迁移本项注册表再保存新身份；无序列号固定首次地址前缀。重配已知序列号时拒绝无法确认或不同设备。注册表部分更新不原子回滚。证据：`custom_components/epson_ef/config_flow.py:37`、`custom_components/epson_ef/config_flow.py:80`、`custom_components/epson_ef/__init__.py:81`、`custom_components/epson_ef/__init__.py:129`。

### 2.2 SC-002 写设置并恢复最后已知状态

实体校验输入并调用语义API；写成功才由协调器复制合并快照、记录字段修订并通知。旧读取不能覆盖读取开始后发生的本地提交；后续新读可校准外部变化。可读设置恢复只补缺失键；无读实体本地值明确assumed_state。恢复校验按类型分别实现，数值转换不等于有限性或范围校验。证据：`custom_components/epson_ef/select.py:82`、`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/coordinator.py:86`、`custom_components/epson_ef/coordinator.py:118`、`custom_components/epson_ef/switch.py:126`、`custom_components/epson_ef/number.py:322`。

### 2.3 SC-003 轮询、慢读故障和重连

快探测先产品探活再读灯时，发布健康/电源；后台可选计划按命令与参数去重、按游标分批推进。命令拒绝或解析失败不替换旧字段，可继续本批；超时/不可达则停批，成功前台产品探活才清blocked。电源变化/重连失效旧代际任务；卸载等待所有自有任务。客户端取消不能撤销固件持锁调用，快请求仍可能被阻塞。证据：`custom_components/epson_ef/api.py:258`、`custom_components/epson_ef/api.py:473`、`custom_components/epson_ef/api.py:503`、`custom_components/epson_ef/coordinator.py:148`、`custom_components/epson_ef/coordinator.py:184`、`custom_components/epson_ef/coordinator.py:210`、`custom_components/epson_ef/coordinator.py:248`。

### 2.4 SC-004 开关机并确认结果

同一媒体实体的电源锁覆盖探测、必要盲切换、确认与刷新。目标状态已满足则不发键；切换后调用wait_for_state，HA传45s确认预算。确认内部HTTP/重试受剩余预算约束，初始探测、按键及后续刷新在外；未确认会刷新并抛HomeAssistantError。API默认参数仍是10s。外部遥控器与raw服务不受该锁保护。证据：`custom_components/epson_ef/media_player.py:65`、`custom_components/epson_ef/media_player.py:159`、`custom_components/epson_ef/media_player.py:174`、`custom_components/epson_ef/api.py:318`、`custom_components/epson_ef/const.py:74`、`custom_components/epson_ef/services.py:51`。

### 2.5 SC-005 定位焦点并安全处理失败

focus锁覆盖完整定位。读POS后按误差计算MIN/MAX限幅脉冲，每次起动尝试均在finally发送OFF；独立任务和shield等待停止清理，抵御重复取消。容差内返回实测位置，不可读返回None；停止未确认或耗尽仍超容差报错，实体成功返回后才提交。固定0.45s暂停不是连续稳定检测，断网仍不能证明物理停止。证据：`custom_components/epson_ef/api.py:735`、`custom_components/epson_ef/api.py:754`、`custom_components/epson_ef/api.py:777`、`custom_components/epson_ef/api.py:803`、`custom_components/epson_ef/number.py:226`、`custom_components/epson_ef/const.py:213`。

### 2.6 SC-006 加载失败清理与卸载

加载按探活/身份、旧实体清理、首刷新、运行时上下文、七平台、服务/监听器装配。异常或取消尝试卸平台，并通过嵌套finally停止诊断、关闭会话、移除上下文，最后项注销服务。正常卸载仅在平台卸载成功后关资源；卸载失败保留上下文。协调器构造位于两段异常保护之间，未由该清理覆盖；清理也不回滚身份Store、注册表或已发生物理写入，自身失败仍有残余边界。证据：`custom_components/epson_ef/__init__.py:270`、`custom_components/epson_ef/__init__.py:305`、`custom_components/epson_ef/__init__.py:329`。

## 3. 场景与四视图追溯

|场景|逻辑|开发/验证|进程|部署|
|-|-|-|-|-|
|SC-001|[接入与身份](logical_view.md)|[配置/身份ST](development_view.md)|[装配与补偿](process_view.md)|[存储与重配](deployment_view.md)|
|SC-002|[状态所有权](logical_view.md)|[实体/恢复用例](development_view.md)|[快照一致性](process_view.md)|[恢复边界](deployment_view.md)|
|SC-003|[快慢读取](logical_view.md)|[故障模型和ST](development_view.md)|[诊断代际与停批](process_view.md)|[固件锁与网络](deployment_view.md)|
|SC-004|[语义控制](logical_view.md)|[电源行为验证](development_view.md)|[电源确认时序](process_view.md)|[确认预算](deployment_view.md)|
|SC-005|[协议边界](logical_view.md)|[取消/未收敛用例](development_view.md)|[安全停止时序](process_view.md)|[物理停止边界](deployment_view.md)|
|SC-006|[装配根](logical_view.md)|[真实HA生命周期](development_view.md)|[关闭任务](process_view.md)|[故障恢复](deployment_view.md)|

验证入口为离线行为/真实HTTP模型测试和独立进程中的真实HA ST，分别验证不同边界；它们不等于全部物理设备验收。证据：`tests/unit/test_protocol_reference.py:56`、`tests/system/conftest.py:1`、`tests/system/test_lifecycle.py:1`、`tests/fixtures/pjctl_contract.json:25`。

## 4. 非功能需求与待确认项

一致性限于本地字段修订和动作锁；安全授权不等同命令安全；没有现场吞吐、RTO/RPO或所有固件保证。真实HA双版本矩阵已经存在，不能继续写成“CI未安装HA”；远端执行结果与新增真机故障验收仍不能从配置推定。证据：`custom_components/epson_ef/coordinator.py:61`、`custom_components/epson_ef/services.py:15`、`.github/workflows/tests.yml:25`、`tests/fixtures/pjctl_contract.json:25`。
