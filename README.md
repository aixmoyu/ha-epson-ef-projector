# ha-epson-ef-projector

[![tests](https://github.com/aixmoyu/ha-epson-ef-projector/actions/workflows/tests.yml/badge.svg)](https://github.com/aixmoyu/ha-epson-ef-projector/actions/workflows/tests.yml)
[![hassfest](https://github.com/aixmoyu/ha-epson-ef-projector/actions/workflows/hassfest.yml/badge.svg)](https://github.com/aixmoyu/ha-epson-ef-projector/actions/workflows/hassfest.yml)
[![hacs](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=aixmoyu&repository=ha-epson-ef-projector&category=integration)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

爱普生 EF 系列投影仪没有 PJLink，没有 ESC/VP21，也没有可用的网页管理界面。它直接使用投影仪固件自带的一个 HTTP 控制接口，把这台设备完整接进了 Home Assistant。

整个过程只发生在局域网内。不需要厂商云服务，不需要在投影仪上开启 USB 调试或网络调试，不需要 ADB，也不依赖任何会随固件升级而失效的临时手段。

## 实体与能力

**开关机与播放控制**
开机、关机，按固件的实际状态判断后再动作，重复调用不会误翻转。音量加减、静音、播放、暂停、上一个、下一个。静音没有状态查询，因此由 Home Assistant 侧记忆，重启后可恢复。

**画面参数**
光源亮度（50–100，与机身滑条同范围）、投影方式（正投／吊装／背投／吊装背投）、投影偏好（色彩／明亮）、动态对比度、红绿蓝三路增益（0–255）。

所有可读参数的固件原始值都以 `raw_value` 属性暴露，便于与机身菜单逐项对照。启动模式的原始值（0/1）以 media_player 的 `standby_mode` 属性透出——它与机身「节能／快速启动」的对应关系尚未逐台核对，因此不提供可写实体。

**对焦与光学**
对焦位置（0–264，闭环定位）、刷新定时器（1–24 小时）、自动对焦触发、测试图案。

**几何校正**
画面放大／缩小、四向位移。变焦与位移的步进量取自真机实测，往返操作可精确回到基线。重置全部校正不提供按钮——它会一次性清空梯形校正，没有回退路径，需要时请用机身菜单或遥控器。

**氛围灯**
开关、亮度、光效模式。这类能力固件只提供写入、不提供读取，因此实体状态标记为假设值（`assumed_state`），并在重启后恢复最后已知值，而不是伪装成真实读数。

**诊断与信息**
灯光累计时长（待机时保留上次读数，并以 `stale` 与 `measured_at` 标明新鲜度）、投射距离、在线状态、固件版本与若干硬件标识属性。

**服务**
`epson_ef.send_key` 发送任意遥控器按键；`epson_ef.raw_request` 透传任意固件命令，结果通过事件返回，供排障与实验使用。两者都能绕开所有实体校验，因此只注册给管理员（`async_register_admin_service`）。

## 兼容性

已在 EF-50 上完整验证。

同一固件平台的其他爱普生智能投影型号理论可用——添加集成时会先做一次连通性校验，通过即可使用。不具备该 HTTP 服务的传统爱普生机型不适用，那类设备请使用官方集成或 PJLink。

## 安装

### Marketplace（Home Assistant 2026.11 及以后）

从 2026.11 起，HACS 已被内置的 Marketplace 取代。点击上方徽章即可直接在你的 Home Assistant 中打开本仓库；也可以手动走到「设置 → Marketplace → 自定义存储库」，添加 `aixmoyu/ha-epson-ef-projector`，类别选「集成」。

> 本仓库正在申请进入官方目录。进入目录之前，只能通过上述链接或自定义存储库安装；进入之后即可在 Marketplace 里直接搜索到。

### HACS（2026.11 之前）

在 HACS 中用「自定义存储库」添加 `https://github.com/aixmoyu/ha-epson-ef-projector`，类别选择「集成」，安装后重启 Home Assistant。

### 手动部署

要求 Home Assistant 2024.4 或更新版本。

```bash
rsync -av custom_components/epson_ef/ \
  <user>@<ha主机>:<ha配置目录>/custom_components/epson_ef/
# 然后重启 Home Assistant 容器
```

### 添加设备

设置 → 设备与服务 → 添加集成 → Epson EF Projector，填入投影仪的局域网 IP。端口保持默认 8080，名称可自定义。

## 已知限制

- 音量只能步进调节，固件不提供当前音量级查询。
- 静音是切换语义且无状态反馈。用实体遥控操作后，Home Assistant 显示的状态可能与之不一致。
- 启动模式只以原始值（0/1）出现在 media_player 的 `standby_mode` 属性里。它与机身「节能／快速启动」的对应关系来自固件菜单定义、未逐台核对，因此不提供可写实体；确认后再以带标签的选择器加回。
- 色温只读取、不可写（`raw_value` 见于属性）。投影仪固件对色温的 0/1/2 与机身菜单「标准／暖色／冷色」不同源，语义未确认，因此不暴露写通路。
- 引擎自动对比度（`auto_contrast`）不提供开关：固件确认接收写命令，但实际画面效果尚未验证，也无法读回。升级会自动清理旧实体；画面参数中的「动态对比度」是另一项已支持的设置。
- 按钮只保留真机上能直接观察、且可用反向操作撤销的那一类：遥控器同款按键（首页／返回／菜单）、自动对焦、画面放大缩小、四向位移。其余命令——信号源切换、无图案自动对焦、各类手动调整界面入口、面板对齐、画面适配、蓝牙音箱模式、墙面颜色自适应、自动梯形校正、避障校正、生成标定图案、智能护眼、相机标定与重力传感器标定，以及重置全部校正——都没有在真机上确认过效果，其中多项会重写几何或标定状态且不可逆，因此在确认前不提供按钮。需要排障时可用 `epson_ef.raw_request` 服务手动发送（仅管理员）。
- 待机（熄屏）状态下灯光时长查询会失败——这正是判断开关机的依据，同时也意味着该传感器只在唤醒时更新。
- 路由器的 DHCP 续租失败会导致待机中的设备主动断开 Wi-Fi（日志特征 `reason=3 DEAUTH_LEAVING, locallyGenerated`），表现为实体不可用。建议为投影仪做静态地址绑定并延长租约。
- 整机断电时无法远程唤醒，这是网络物理中断导致的硬件限制，遥控器是最终手段。
- 投影仪 IP 变化后，请使用集成详情页的「重新配置」更新地址。

## 安全

投影仪固件内置的认证凭据是同平台机型通用的常量，本仓库的代码中包含该值。这并非本项目引入的漏洞——任何持有该设备的人都能提取出来——但也意味着，能访问 8080 端口的人就能控制这台投影仪。请勿将该端口映射到公网。

`raw_request` 与 `send_key` 能发送任意固件命令，包括会重写标定状态与几何校正的命令。两者通过 `async_register_admin_service` 注册，只有 Home Assistant 管理员可以调用；自动化与脚本调用沿用创建者的权限。

## 声明

本项目为非官方社区项目，与 Seiko Epson Corporation 及其关联公司无任何隶属或合作关系。Epson 及相关名称、商标归其权利人所有，文中提及仅用于标识兼容的设备型号。

协议信息通过对自有设备的行为观察与固件公开组件的分析获得，仅用于个人设备的互操作目的。使用本项目产生的任何后果由使用者自行承担。

## 开发

测试套件不依赖 Home Assistant，可在任意装有 `aiohttp` 的环境中运行：

```bash
python3 -m pytest tests/ -q
ruff check custom_components tests --select F,E9
```

[tools/](tools/) 下有两个独立脚本，只依赖 `aiohttp`，用于排查连接问题与真机验收，说明见 [tools/README.md](tools/README.md)。

## 许可

[Apache License 2.0](LICENSE)
