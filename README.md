# Epson EF Projector

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/logo-dark.svg">
  <img src="assets/brand/logo.svg" alt="Epson EF Projector" width="760">
</picture>

[![Tests](https://github.com/aixmoyu/ha-epson-ef-projector/actions/workflows/tests.yml/badge.svg)](https://github.com/aixmoyu/ha-epson-ef-projector/actions/workflows/tests.yml)
[![Hassfest](https://github.com/aixmoyu/ha-epson-ef-projector/actions/workflows/hassfest.yml/badge.svg)](https://github.com/aixmoyu/ha-epson-ef-projector/actions/workflows/hassfest.yml)
[![Release](https://img.shields.io/github/v/release/aixmoyu/ha-epson-ef-projector?style=flat-square)](https://github.com/aixmoyu/ha-epson-ef-projector/releases/latest)
[![License](https://img.shields.io/github/license/aixmoyu/ha-epson-ef-projector?style=flat-square)](LICENSE)
[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5?style=flat-square)](https://www.hacs.xyz/docs/faq/custom_repositories/)

[功能](#功能) · [安装](#安装) · [Dashboard widget](#dashboard-widget) · [配置与数据更新](#配置与数据更新) · [问题反馈](https://github.com/aixmoyu/ha-epson-ef-projector/issues) · [贡献指南](CONTRIBUTING.md)

在 Home Assistant 中通过局域网控制 Epson EF 系列投影仪：开关机、调节画面、对焦和查看设备状态。使用固件内置的 pjctl HTTP 接口，无需厂商云服务、USB 调试、网络调试或 ADB。

> **第三方声明**：本项目由社区独立开发和维护，与 Seiko Epson Corporation、其关联公司及 Home Assistant 官方不存在隶属、合作或背书关系，不是 Epson 官方应用。Epson 及相关商标归其权利人所有，项目标志为独立设计。不同型号、地区及固件的接口能力可能不同；项目提供的功能以设备实际支持情况为准。

## 功能

- 35 个实体，涵盖媒体控制、画面设置、对焦、氛围灯和设备信息。
- 本地通信，通过设备 IP 添加，无需登录账号。
- 电源和在线状态默认每 15 秒更新，可调整为 5～300 秒。
- 设置与扩展信息在后台分批读取，开机、重连或设置写入后提前刷新。
- 支持多台设备，每台设备独立配置。

| 功能 | 支持内容 | 说明 |
|---|---|---|
| 电源与媒体 | 开机、关机、音量加减、静音、播放、暂停、上一项、下一项 | 音量无当前级别读数；静音状态由 HA 记忆 |
| 画面参数 | 光源亮度、投影方式、投影偏好、动态对比度、RGB 增益 | 光源亮度 50～100%，RGB 各 0～255 |
| 设备设置 | 自动校正、墙色自适应、移动感应、智能护眼、开机校正、画面静音、测试图案 | 能力随固件而异 |
| 对焦与刷新 | 对焦位置、自动对焦、刷新定时器 | 对焦位置 0～264，定时器 1～24 小时 |
| 画面位置 | 放大、缩小、上移、下移、左移、右移 | 步进操作；不提供重置全部校正按钮 |
| 遥控按键 | 首页、返回、菜单 | 可用于自动化 |
| 氛围灯 | 氛围灯、迎宾灯、触控感应灯、亮度与光效模式 | 无状态回读，显示 HA 保存的最后已知值 |
| 设备信息 | 光源累计时长、投射距离、在线状态、固件与硬件属性 | 距离使用 m，时长使用 h；部分信息仅开机可读 |

实体构成为：1 个媒体播放器、2 个传感器、1 个连通性传感器、10 个开关、4 个选择器、7 个数值实体和 10 个按钮。具体名称与可用状态可在设备的实体列表中查看。

### 兼容性

需要 **Home Assistant 2024.12.0 或更高版本**，投影仪须提供 pjctl HTTP 服务，并允许 HA 访问其局域网地址，默认端口为 **8080**。

现有固件实测记录主要来自 **HB71**，不代表所有 EF 型号或所有固件均支持全部功能。添加时的连接校验只确认接口可达。现有离线回归测试不替代真实 HA 与真机验收，近期并发、状态合并及配置流程的修复尚待真机复验。

## 安装

### Marketplace（Home Assistant 2026.11 及以后）

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=aixmoyu&repository=ha-epson-ef-projector&category=integration)

[Home Assistant 2026.11](https://www.home-assistant.io/blog/2026/11/04/release-202611/#welcome-to-the-marketplace) 起，HACS 已整合为内置 Marketplace。点击上方按钮，或打开「设置 → Marketplace → 自定义存储库」，添加以下仓库，类别选择 **Integration / 集成**：

```text
https://github.com/aixmoyu/ha-epson-ef-projector
```

安装后重启 HA。若目录搜索不到本项目，使用自定义存储库添加。

### HACS（Home Assistant 2026.11 之前）

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=aixmoyu&repository=ha-epson-ef-projector&category=integration)

打开 HACS → 右上角菜单 → 自定义存储库，添加上述仓库地址，类别选择 **Integration / 集成**，下载后重启 HA。

### 手动安装

从 [Releases](https://github.com/aixmoyu/ha-epson-ef-projector/releases/latest) 下载源代码 ZIP，将其中的 `custom_components/epson_ef` 整个目录复制到 HA 配置目录的 `custom_components/` 下，再重启 HA。

### 添加设备

1. 打开「设置 → 设备与服务 → 添加集成」，搜索 **Epson EF Projector**。
2. 输入投影仪的局域网 IP，端口通常保持 **8080**，名称可自定义。
3. 提交并通过连接校验后，自动创建设备与实体。

无需配置 YAML。建议在路由器中为投影仪保留固定 IP；首次添加时先开机，方便读取设备身份和设置。

## Dashboard widget

使用 HA 原生 Media control 和 Tile 卡片，不依赖其他前端插件。在仪表盘中添加「手动」卡片，粘贴下方 YAML。

**下方所有 `entity` 均为示例 ID**：先从「设备与服务 → Epson EF Projector → 实体」复制实际实体 ID，再逐一替换。点击 Tile 卡片可打开实体详情，调整数值、选择模式或触发自动对焦。

```yaml
type: vertical-stack
cards:
  - type: media-control
    entity: media_player.epson_ef
  - type: grid
    columns: 2
    square: false
    cards:
      - type: tile
        entity: number.epson_ef_light_output
        name: 光源亮度
        icon: mdi:brightness-percent
        color: amber
      - type: tile
        entity: number.epson_ef_focus
        name: 对焦位置
        icon: mdi:focus-field
        color: blue
      - type: tile
        entity: button.epson_ef_auto_focus
        name: 自动对焦
        icon: mdi:auto-fix
        color: cyan
        tap_action:
          action: more-info
      - type: tile
        entity: select.epson_ef_projection
        name: 投影方式
        icon: mdi:projector
        color: indigo
      - type: tile
        entity: sensor.epson_ef_light_hours
        name: 光源累计时长
        icon: mdi:timer-outline
        color: orange
      - type: tile
        entity: sensor.epson_ef_distance
        name: 投射距离
        icon: mdi:ruler
        color: teal
```

[HA Media control 卡片文档](https://www.home-assistant.io/dashboards/media-control/) · [HA Tile 卡片文档](https://www.home-assistant.io/dashboards/tile/)

## 配置与数据更新

在集成的「配置」中调整轮询间隔，单位为秒，默认 **15 秒**，范围 **5～300 秒**。这个间隔用于电源和在线状态；画面设置、投射距离与扩展信息在后台分批读取，不保证每个间隔内全部更新。

开关机操作等待设备确认，整轮预算为 45 秒；到期仍未确认会刷新状态并报错。

读取失败或设备待机时，部分字段会保留最近的缓存值。光源累计时长通过 `stale` 与 `measured_at` 属性标明是否沿用旧值及最后测量时间。可回读的设置实体提供 `raw_value` 属性，便于与机身菜单对照。

投影仪 IP 变化后，在集成菜单选择「重新配置」。已保存序列号时会核对设备身份，避免将另一台设备替换到原条目；若提示无法确认身份，先唤醒原设备再重试。

### 状态与功能限制

- **音量与静音**：音量只能步进调节，没有当前音量级读数；静音为切换操作，无状态反馈，使用实体遥控器后 HA 显示可能与实际不同。
- **氛围灯**：没有可用的状态回读，实体标记为假设状态（`assumed_state`），重启后恢复最后已知值。
- **启动模式与色温**：仅以媒体播放器属性 `standby_mode`、`color_temp` 提供原始值。与机身菜单标签的对应关系尚未确认，不提供可写实体。
- **对比度**：支持画面设置中的动态对比度；引擎自动对比度 `auto_contrast` 的实际效果与回读尚未确认，不提供开关。
- **几何与标定**：不提供重置全部校正、相机标定等按钮，部分操作会清空或改写现有校正且无法回退。需要时使用机身菜单或遥控器。
- **唤醒与读数**：断电或网络不可达时无法通过 HTTP 唤醒。光源时长、距离及部分设置仅开机可读，待机期间可能显示最后已知值。

## 安全、故障与移除

- **网络访问**：固件内置的 Digest 认证凭据为同平台设备共用的固定值，并非用户独立密码。能够访问控制接口的设备可能控制投影仪，请勿将 8080 端口映射到公网。
- **连接失败**：检查设备供电、IP、端口及网络隔离规则；确认 HA 能访问投影仪所在局域网。接口可达但部分实体不可用时，先开机等待后台读取，并核对型号与固件差异。
- **反馈问题**：在集成菜单下载诊断后提交 [Issue](https://github.com/aixmoyu/ha-epson-ef-projector/issues)，附上型号、固件版本和复现步骤。诊断会对已知的地址与序列号字段脱敏，公开前仍请检查内容及 HA 添加的外层元数据，不要上传 HA 备份。
- **移除集成**：先在「设备与服务」删除对应条目，再通过 Marketplace / HACS 卸载或删除手动安装目录，重启 HA。移除不会重置投影仪的画面、对焦或校正设置。

### 高级操作

`epson_ef.send_key` 可发送遥控按键，`epson_ef.raw_request` 可透传固件命令并通过 `epson_ef_response` 事件返回结果。多台设备时请指定目标媒体播放器的 `entity_id`；省略时使用第一个已加载的条目。

这两项操作均注册为管理员服务，但没有固件命令白名单，原始请求也不会经过实体操作的互斥保护。错误命令可能改写几何校正、标定或其他设备设置。带用户身份的调用要求管理员权限；不带用户身份的自动化或脚本调用可以执行，不能据此认为每次调用都校验了创建者权限。权限行为见 [HA 管理员服务实现](https://github.com/home-assistant/core/blob/2024.12.0/homeassistant/helpers/service.py#L1010-L1045)。

## 开发验证

开发流程、架构约束和文档同步要求见[贡献指南](CONTRIBUTING.md)。修改代码前先阅读[架构索引](docs/architecture/README.md)及目标模块产物。

测试统一放在 `tests/`：`unit/` 为离线 UT 与组件测试，`system/` 为真实 HA ST，`support/` 存放共享设备模型代码，`fixtures/` 存放冻结协议与设备样本。默认 `pytest` 或 `pytest tests/` 仅收集离线层；ST 使用独立配置显式运行。

离线 UT 与独立协议模型测试不安装 Home Assistant：

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest tests/unit/ -q
python3 -m unittest discover -s tests/unit -t . -v
python3 tools/check_mutations.py
```

真实 HA 系统测试请使用独立虚拟环境。最低支持版本用 Python 3.12 安装 `requirements-st-min.txt`；当前测试基线用 Python 3.14 安装 `requirements-st-current.txt`，两者均同时安装 `requirements-dev.txt`：

```bash
python -m pip install -r requirements-dev.txt -r requirements-st-current.txt
coverage run --data-file=coverage-ut -m unittest discover -s tests/unit -t . -v
coverage run --data-file=coverage-st -m pytest -c tests/system/pytest.ini tests/system/ -q
coverage combine --keep coverage-ut coverage-st
coverage json --fail-under=0 -o coverage.json
coverage report
```

UT 和 ST 必须在不同进程运行，避免离线 HA 替身污染真实运行时。CI 在两个 HA 版本执行以上流程，合并生产代码的语句与分支覆盖率门禁为 95%。ST 使用真实 HA 加载、状态机、服务、注册表及恢复逻辑，通过真实 HTTP 连接独立设备模型；覆盖全部 35 实体，并验证权限、身份迁移、重配、卸载和失败清理。

模型依据、APK 哈希及局限在 `tests/fixtures/pjctl_contract.json`，脱敏只读真机样本在 `tests/fixtures/hb71_readonly_capture.json`。运动速度变化、延迟、断连和丢 ACK 为注入场景，不代表所有机型的实测物理行为。设备烟测与副作用见[工具说明](tools/README.md)。

## 许可证

[Apache-2.0](LICENSE)。
