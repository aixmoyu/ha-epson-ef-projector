# 开发与调试工具

设备脚本只依赖 Python 3.10+ 与 `aiohttp`。它们用于连接与电源烟测；全部实体与 HA 生命周期由仓库的 `tests/system/` 验证。

先将 `EPSON_HOST` 设为投影仪地址，再按需执行设备脚本：

```bash
python3 -m pip install aiohttp
python tools/diagnose_state.py "$EPSON_HOST"
python tools/verify_full.py "$EPSON_HOST"
```

地址也可通过 `EPSON_HOST` 提供；缺失即退出。两个设备脚本支持 `--port`，默认 8080。

## 设备脚本

| 脚本 | 操作与结果 |
|-|-|
| [`diagnose_state.py`](diagnose_state.py) | 默认只读查询产品、灯时、销售地区和启动模式；遇网络超时停止继续排队。只有显式传 `--toggle-power` 才发送一次盲切换电源键。 |
| [`verify_full.py`](verify_full.py) | 读取产品、灯时、启动模式和序列号，发送 HOME，已知启动模式同值回写并读回，执行关机／唤醒回环；最后尝试恢复原始电源状态并关闭连接。 |

输出均为 JSON；有失败返回非零退出码。失败、不可达与未知不能作为待机证明。`verify_full.py` 不会在启动模式读取失败时写默认值；恢复失败也会记录为失败。

`--power-timeout` 为每次电源确认的整轮预算，默认 45 秒；HB71 实测系统唤醒后引擎可读延迟约 17 秒，原 10／15 秒预算不足。

验收脚本会改变设备电源状态与当前界面（HOME 无法自动恢复原页面）。`--standby-wait` 指定关机后等待秒数，默认 15；等待本身不证明进入深待机。NOTIFY 的成功响应只表示请求接收，不能证明物理效果；脚本不是全部 35 实体或真实 HA 系统验收。

部分只读命令在特定电源状态下也可能阻塞固件服务。客户端超时不代表服务端释放了全局 `cmdlock`；持续不可达时应停止排查并检查设备。

## 定向变异门禁

```bash
python3 -m pip install -r requirements-dev.txt
python tools/check_mutations.py
```

[`check_mutations.py`](check_mutations.py) 在临时副本中分别破坏 Digest 摘要、URL、设置命令、开机实现及 token size，并检查对焦容差、诊断任务去重、仅诊断字段提交和停止状态等关键条件。要求行为断言检出每个破坏，导入失败和超时不算检出。不会修改原工作树或访问真机；本机回环 HTTP 用于独立协议验证。这是已知盲区的哨兵集合，不是全项目变异覆盖率。

[`enum_map.json`](enum_map.json) 为固件命令枚举参考。共享模型代码位于 `tests/support/`；测试基准与 APK 哈希、调用点、只读真机响应样本位于 `tests/fixtures/`；它们不能从生产常量自动生成。
