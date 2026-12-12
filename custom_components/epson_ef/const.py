"""Constants for the Epson EF Projector integration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True, kw_only=True)
class SelectOption:
    """A firmware value and its existing user-facing label."""

    value: str
    label: str


@dataclass(frozen=True, slots=True, kw_only=True)
class SettingDefinition:
    """A readable/writable setting; key also identifies its entity/translation."""

    key: str
    get_command: str
    set_command: str
    options: tuple[SelectOption, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class AmbientSwitchDefinition:
    """A write-only ambient-light switch."""

    key: str
    icon: str
    kind: int


@dataclass(frozen=True, slots=True, kw_only=True)
class AmbientModeDefinition:
    """A verified ambient-light effect slot."""

    label: str
    mode: int


@dataclass(frozen=True, slots=True, kw_only=True)
class ColorGainDefinition:
    """One entity projecting a channel of the shared RGB gain setting."""

    key: str
    icon: str
    channel: int


@dataclass(frozen=True, slots=True, kw_only=True)
class ButtonDefinition:
    """A semantic action; pjctl parameter encoding belongs to EpsonApi."""

    key: str
    icon: str
    action: Literal["key", "auto_focus", "zoom", "shift"]
    keycode: int = 0
    direction: int = 0
    dx: int = 0
    dy: int = 0


DOMAIN = "epson_ef"

CONF_PORT = "port"
CONF_POLL_INTERVAL = "poll_interval"

DEFAULT_NAME = "Epson EF Projector"
DEFAULT_PORT = 8080
DEFAULT_POLL_INTERVAL = 15
# 2026-12-12 HB71 HTTP 唤醒 + ADB dumpsys power 独立观测：Android
# 先 Awake，LIGHT_TIME 约 17.3s 后才 SUCCESS。原 10s 会过早失败；
# 用 45s 作为整轮确认预算（含 HTTP），不是所有设备的唤醒耗时承诺。
POWER_CONFIRM_TIMEOUT = 45.0

# Native control API (WebApiSrv, fixed by the projector firmware — not user specific)
API_PATH = "/api/pjctl"
DIGEST_USER = "EPSONICL"
DIGEST_REALM = "Secret Zone"
# Credentials are baked into the projector firmware (all HB7x-family units),
# not something tied to a particular installation.
DIGEST_PASSWORD = "qYT_h*Gm+RLx7|,Z!D##q6z%dQSc3vn/"

KEYCODE_SEND = "NOTIFY_KEYEVENT"

# 启动模式(PJ_STANDBY_MODE):固件以 0/1 存储,但 0/1 对应的语义
# (节能 / 快速启动)来自固件菜单定义,未在真机上逐台核对,存在反向的可能。
# 语义未确认 ⇒ 不暴露可写实体;原始值仅作为 media_player 的只读属性
# standby_mode 透出,由用户自行与机身菜单对照。
# 恢复条件:真机确认 0/1 与机身选项的对应关系后,再以带标签的 select 暴露。


# 同值回写法实测可写的设置项(0/1 型开关)。
# 具名定义:key 同时是唯一后缀、翻译键与协调器缓存键。
# 注:refresh 不在此表——GET_REFRESH 返回的是刷新定时器小时数(1–24)而非 0/1;
# SET_REFRESH "1" 是「立即开始刷新并关机」。现为 number 实体(refresh_timer)。
WRITABLE_SWITCHES: tuple[SettingDefinition, ...] = (
    SettingDefinition(
        key="auto_correction",
        get_command="CONFIG_GET_AUTO_CORRECTION",
        set_command="CONFIG_SET_AUTO_CORRECTION",
    ),
    SettingDefinition(
        key="auto_fit_wall_color",
        get_command="CONFIG_GET_AUTO_FIT_WALL_COLOR",
        set_command="CONFIG_SET_AUTO_FIT_WALL_COLOR",
    ),
    SettingDefinition(
        key="movement_sensor",
        get_command="CONFIG_GET_MOVEMENT_SENSOR",
        set_command="CONFIG_SET_MOVEMENT_SENSOR",
    ),
    SettingDefinition(
        key="smart_eye_protection",
        get_command="CONFIG_GET_SMART_EYE_PROTECTION",
        set_command="CONFIG_SET_SMART_EYE_PROTECTION",
    ),
    SettingDefinition(
        key="startup_correction",
        get_command="CONFIG_GET_STARTUP_CORRECTION",
        set_command="CONFIG_SET_STARTUP_CORRECTION",
    ),
    SettingDefinition(
        key="vmute", get_command="CONFIG_GET_VMUTE", set_command="CONFIG_SET_VMUTE"
    ),
)

# 多档设置(档位=原始 API 值)
# 具名定义:读写命令与 value/label 选项;避免消费者依赖元组宽度。
# 标签依据机身菜单选项定义:
#   投影方式(正投/吊装/背投/吊装背投),读写回环已实测
#   动态对比度(关/正常/高速)
#   投影偏好(色彩/明亮),变值回环已实测
# 未列入本表的命令(真机验证前不暴露写通路):
#   色温(CONFIG_SET_COLOR_TEMP):pjctl 的 0/1/2 与机身菜单「标准/暖色/冷色」
#   不同源(机身走 Android 全局设置),原始值语义未确认。读通路
#   CONFIG_GET_COLOR_TEMP 仍作为只读诊断值保留在 coordinator 的 diag 中。
WRITABLE_SELECTS: tuple[SettingDefinition, ...] = (
    SettingDefinition(
        key="dynamic_contrast",
        get_command="CONFIG_GET_DYNAMIC_CONTRAST",
        set_command="CONFIG_SET_DYNAMIC_CONTRAST",
        options=(
            SelectOption(value="0", label="关"),
            SelectOption(value="1", label="正常"),
            SelectOption(value="2", label="高速"),
        ),
    ),
    SettingDefinition(
        key="projection",
        get_command="CONFIG_GET_PROJECTION",
        set_command="CONFIG_SET_PROJECTION",
        options=(
            SelectOption(value="0", label="正投"),
            SelectOption(value="1", label="吊装"),
            SelectOption(value="2", label="背投"),
            SelectOption(value="3", label="吊装/背投"),
        ),
    ),
    # PICTURE 实为投影偏好,写通路因 size=token 数修复而打通(变值回环
    # 35→6→35 实测):色彩=35 / 明亮=6
    SettingDefinition(
        key="picture_preference",
        get_command="CONFIG_GET_PICTURE",
        set_command="CONFIG_SET_PICTURE",
        options=(
            SelectOption(value="35", label="色彩"),
            SelectOption(value="6", label="明亮"),
        ),
    ),
)

# 光源亮度滑条范围(min 50 / max 100 / step 5,与机身滑条一致)
LIGHT_OUTPUT_MIN = 50
LIGHT_OUTPUT_MAX = 100
LIGHT_OUTPUT_STEP = 5

# 刷新定时器(与机身「定时器(小时)」滑条一致:读 CONFIG_GET_REFRESH,范围 1–24)
REFRESH_TIMER_MIN = 1
REFRESH_TIMER_MAX = 24
REFRESH_TIMER_STEP = 1

# 手动对焦(CONFIG_GET_FOCUS "POS"/"RANGE",SET_FOCUS "INC"/"DEC"/"MIN"/"MAX"/"OFF")。
# HB71 实测 RANGE="0 264"。
#
# ⚠️ 2026-11-07 真机复测纠正了此前对 INC/DEC 步长的假设:
#   - **换向后第一步 ±10**,之后同向每步 **仅 ±1**(与空闲时长无关:
#     静置 15s 后再 INC 仍是 +1,只有方向反转才会让下一步变粗)。
#   例:INC 124→134(+10)、134→135(+1)、135→136(+1)…;
#       DEC 139→129(−10)、129→128(−1)…
#   因此"按 ±10 换算步数"的旧算法无法把焦点送到远距离目标
#   (实测:目标 150、起点 89 时只到 128 就放弃)。
#
# 正确的绝对定位方式(实测验证):SET_FOCUS "MAX"/"MIN" 连续移动、
# "OFF" 停止。闭环"按剩余距离定时 + OFF + 回读 POS"可精确到位
# (目标 60/200/94 误差 0,120 误差 2)。
FOCUS_MIN = 0
FOCUS_MAX = 264
# INC/DEC 单步位移(仅用于需要微调一格时)
FOCUS_STEP_UNIT = 1
# 连续移动速度:实测 MAX 连续移动约 65 单位/秒
FOCUS_TRAVEL_UNITS_PER_SEC = 65.0
# 单次连续移动的时长上下限(秒)
FOCUS_MIN_PULSE_S = 0.10
FOCUS_MAX_PULSE_S = 2.0
# 闭环定位的接受误差(固件 POS 分辨率 1,留 2 个单位的裕量)
FOCUS_TOLERANCE = 3
# 闭环定位最多尝试次数
FOCUS_GOTO_MAX_ATTEMPTS = 14
# 此前注释称“连续两次读数一致视为停稳”；核对实现后更正：每个
# OFF 后固定等待此时长，再在下一次迭代读 POS，并未检测连续稳定读数。
FOCUS_SETTLE_POLL = 0.45

# 氛围灯开关(SET_AMBIENT_LIGHT,写-only:GET 子索引本机全部 FAIL,
# 机身 UI 读侧也只回静态默认值,故开关为乐观状态)。
# 具名定义:key、icon 与子索引 kind;kind 3 的写格式 "3 <01> 48"
AMBIENT_LIGHT_SWITCHES: tuple[AmbientSwitchDefinition, ...] = (
    AmbientSwitchDefinition(
        key="ambient_light", icon="mdi:lightbulb-on-outline", kind=3
    ),
    AmbientSwitchDefinition(key="welcome_light", icon="mdi:party-popper", kind=4),
    AmbientSwitchDefinition(key="touch_sensor_light", icon="mdi:gesture-tap", kind=5),
)

# SET_AMBIENT_LIGHT 的完整参数表 —— kind token 即首参数:
#   "1 <mode> 48" 切光效模式(MODE1..4=3..6;11=临时预览槽,不暴露)
#   "3 <01> 48"   开/关灯(48=EFFECT_DEFAULT 固件常量)
#   "9 <0-255> 48" 灯效亮度(固件 0–255;UI 0–100 线性映射 ×2.55)
#   "255"         恢复氛围灯出厂设置(会清用户光效配置,不暴露)
# GET_AMBIENT_LIGHT "3"/"4"/"5"/"31"/"32" 为读通路,本机(HB71)全部 FAIL,
# 故相关实体均为乐观状态。
AMBIENT_BRIGHTNESS_MIN = 0
AMBIENT_BRIGHTNESS_MAX = 100
AMBIENT_BRIGHTNESS_STEP = 1
# 固件亮度 0–255 与 UI 0–100 的换算(线性映射)
AMBIENT_BRIGHTNESS_FW_SCALE = 255.0 / 100.0
# 光效模式选项 → SET_AMBIENT_LIGHT 首参数值
AMBIENT_MODE_OPTIONS: tuple[AmbientModeDefinition, ...] = (
    AmbientModeDefinition(label="模式1", mode=3),
    AmbientModeDefinition(label="模式2", mode=4),
    AmbientModeDefinition(label="模式3", mode=5),
    AmbientModeDefinition(label="模式4", mode=6),
)

# CONFIG_SET_QC 首 token 为子命令,完整参数表(真机 ± 回环验证):
#   "0 <角0-3> <dx> <dy>" (size=4) 角点调整(0=左上/1=右上/2=右下/3=左下,
#       步进 1,1,2,4,7,10,15 随长按重复加速)
#   "1 ±104"  (size=2) 变焦步进,+ = 放大(四角外扩,- = 缩小)
#   "2 dx dy" (size=3) 画面位移,单步 13(+x=右,+y=下)
#   "3 0/1"   (size=2) 冻结/恢复几何自动调整(进出瞬态,不暴露)
#   "4 1/0"   (size=2) 进入/退出调整模式(真机实测非必需,不发送)
#   "5"       (size=1) 重置全部校正(与机身「重置校正」同款)
# 真机回环:'1 104'→'-104' 与 '2 13 0'→'-13 0' 的 GET_QC 八 token 四角
# 坐标均精确回到基线,零残差;GET_QC 与写通路同源可读。
QC_ZOOM_STEP = 104
QC_SHIFT_STEP = 13

# 测试图案(GET_ESCVP 透传 MCU 串口命令;无需 debug 模式)。
# "2 AGPATTERN <code>":00=关闭,01=初始图案;
# 完整码表 00-19 中,其余图案视觉语义未确认,只暴露开/关。
TEST_PATTERN_ON = "2 AGPATTERN 01"
TEST_PATTERN_OFF = "2 AGPATTERN 00"

# 色彩增益(CONFIG_GET/SET_COLOR_GAIN):
# GET(params="0")→ "R G B" 三元组(实机 81 90 100);SET params="R G B"
# size=3,0–255 全范围精确读写(0/1/50/150/200/255 变值回环实测),
# 不受投影偏好切换影响。菜单里的 ColorTuner 走 Android Settings.Global,
# 与本命令不同源(勿混淆)。
COLOR_GAIN_MIN = 0
COLOR_GAIN_MAX = 255

COLOR_GAIN_CHANNELS: tuple[ColorGainDefinition, ...] = (
    ColorGainDefinition(key="color_gain_red", icon="mdi:palette", channel=0),
    ColorGainDefinition(key="color_gain_green", icon="mdi:palette", channel=1),
    ColorGainDefinition(key="color_gain_blue", icon="mdi:palette", channel=2),
)


# Remote key names -> Android keycodes
KEYCODES: dict[str, int] = {
    "HOME": 3,
    "BACK": 4,
    "MENU": 82,
    "DPAD_UP": 19,
    "DPAD_DOWN": 20,
    "DPAD_LEFT": 21,
    "DPAD_RIGHT": 22,
    "DPAD_CENTER": 23,
    "VOLUME_UP": 24,
    "VOLUME_DOWN": 25,
    "POWER": 26,
    "MEDIA_PLAY": 126,
    "MEDIA_PAUSE": 127,
    "MEDIA_PLAY_PAUSE": 85,
    "MEDIA_NEXT": 87,
    "MEDIA_PREVIOUS": 88,
    "MUTE": 164,
    "SLEEP": 223,
    "WAKEUP": 224,
    "TV_INPUT_COMPONENT_1": 242,
    "TV_INPUT_HDMI_1": 243,
    "TV_INPUT_HDMI_2": 244,
    "TV_INPUT_HDMI_3": 245,
}

# How often (in polls) to refresh slow-changing diagnostic values
DIAGNOSTIC_EVERY_N_POLLS = 12


# 具名按钮定义:key、icon 与语义动作;API 层负责命令与参数编码。
#
# 曝光规则(0.0.4 起,按 HACS 评审意见收紧):只暴露"按键注入/步进"这一类
# 按钮 —— 效果在真机上即时可观察,且可用反向操作撤销。home/back/menu 是
# 遥控器同款键注入;变焦与位移走 CONFIG_SET_QC 步进,经真机 ± 回环零残差
# 验证;auto_focus 是单次镜头对焦,可重复执行。
# 其余一律不暴露:凡是会重写几何校正、标定状态或整机模式的命令,在真机
# 确认前都不做成按钮 —— "返回 SUCCESS" 只证明 HTTP 通路打通,不证明动作
# 真的发生在用户设备上,而后者的代价不可逆。
# 判据是"本仓库能否拿出真机证据",不是"看着应该没事":注释里只写了
# 作用、没写实测结论的命令,一律按未验证处理。
#
# 未列入本表的命令及其原因(禁止凭命名推测加回):
#   - NOTIFY_KEYEVENT "243" (KEYCODE_TV_INPUT_HDMI_1): 实验性,固件可能忽略。
#   - NOTIFY_PATTERNLESS_AUTO_FOCUS: 无图案自动对焦,效果未在真机确认。
#   - NOTIFY_APP_MANUAL_ZOOM / _MANUAL_FOCUS / _MANUAL_QC / _MANUAL_SHIFT:
#     只是把用户送进机身的手动调整界面;本集成已有等价的变焦/位移/对焦
#     实体,重复且效果未逐项确认。
#   - NOTIFY_APP_FLOATING_SETTINGS / NOTIFY_APP_ERROR_WARNING: 只唤出机身
#     界面,按说无副作用,但注释里从未写下实测结论,同样按未验证处理。
#     确认"按下后界面确实弹出且无其它状态变化"后可加回。
#   - NOTIFY_APP_PANELALIGNMENT / _SCREENFIT: 会重写面板对齐与画面适配的
#     几何结果,后果不可逆,确认前不暴露。
#   - NOTIFY_APP_BTSPK_MODE: 把整机切到蓝牙音箱模式,可能断开当前网络会
#     话,未在真机确认前不暴露。
#   - NOTIFY_CAMERA_CALIBRATION / NOTIFY_DEPTH_GSENSOR_CALIBRATION: 会改写
#     用户真机上的标定状态,后果不可逆,确认前不暴露。
#   - NOTIFY_FRAMEFIT / NOTIFY_GENERATE_CAMERA_PATTERN /
#     NOTIFY_SMART_EYE_PROTECTION: 效果未在真机确认。
#   - NOTIFY_AUTO_FIT_WALL_COLOR: 重写墙面颜色校正结果,属标定类。
#   - NOTIFY_AUTO_CORRECTION / NOTIFY_OBSTACLE_AVOIDANCE: 重写梯形与避障
#     校正结果,属标定类。
#   - CONFIG_SET_QC "5" (geometry_reset): 一次性清空全部几何校正。动作本身
#     可解释,但上方两条自动校正移出后,保留它就等于留一个没有回退路径的
#     单向破坏性按钮,故一并移出;需要重置时用机身菜单或遥控器。
#     api.py 的 geometry_reset() 方法保留,供工具脚本与排障使用。
BUTTON_DEFS: tuple[ButtonDefinition, ...] = (
    ButtonDefinition(key="home", icon="mdi:home", action="key", keycode=3),
    ButtonDefinition(key="back", icon="mdi:arrow-left", action="key", keycode=4),
    ButtonDefinition(key="menu", icon="mdi:menu", action="key", keycode=82),
    # 单次镜头自动对焦:真机效果可见,不写标定或几何状态。
    ButtonDefinition(key="auto_focus", icon="mdi:auto-fix", action="auto_focus"),
    ButtonDefinition(
        key="zoom_in", icon="mdi:magnify-plus", action="zoom", direction=1
    ),
    ButtonDefinition(
        key="zoom_out", icon="mdi:magnify-minus", action="zoom", direction=-1
    ),
    ButtonDefinition(key="shift_up", icon="mdi:arrow-expand-up", action="shift", dy=-1),
    ButtonDefinition(
        key="shift_down", icon="mdi:arrow-expand-down", action="shift", dy=1
    ),
    ButtonDefinition(
        key="shift_left", icon="mdi:arrow-expand-left", action="shift", dx=-1
    ),
    ButtonDefinition(
        key="shift_right", icon="mdi:arrow-expand-right", action="shift", dx=1
    ),
)


# Optional reads run independently of fast liveness/power polls. The batch has
# a total budget; unfinished reads resume at the next fast poll instead of
# repeatedly starving later commands behind an unresponsive early probe.
# 2026-12-12 WebApiSrv 逆向确认：服务端 cmdlock 串行覆盖 Binder 调用。
# 客户端取消/超时不代表该锁释放；可选请求超时后本批停止，成功的快探测
# 才恢复可选读取。客户端 task 独立不保证固件快请求不被慢命令阻塞。
DIAGNOSTIC_BATCH_TIMEOUT = 8.0
DIAGNOSTIC_REQUEST_TIMEOUT = 2.0
DIAGNOSTIC_READ_PAUSE = 0.2
