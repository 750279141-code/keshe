# 地质样品运输监控终端（课题二）

一个可运行的“样品运输监控终端 + 监控平台”双角色 C 语言项目，面向课程课题二与《车载定位数据协议 V2.1》验收。项目同时提供 PC 模拟环境与 FS6818 嵌入式 Linux 硬件适配层，包含协议编解码、多线程业务、LED 四态图形、数码管/按键、GPS、温度/箱门采集、风扇/蜂鸣器联动、历史轨迹上传以及可重复的自动化验收测试。

> 终端角色与平台角色在同一个可执行文件中，用 `--role` 区分；TCP 连接严格遵循协议：**平台是服务器，终端是客户端**。
> 终端默认手机号 091111222201、终端 ID 091111222201。平台下发的 `0x8001 / 0x8811 / 0x8812 / 0x8813 / 0x8818 / 0x8819` 以及终端 `0x0001 / 0x0002 / 0x0019 / 0x0200` 均已实现。实验按协议约定省略注册/鉴权，连接后直接上报 0x0200。

## 1. 功能清单（对应课程要求）

| 课程要求 | 实现位置 | 说明 |
|---|---|---|
| 采集温度、GPS、箱门状态，控制风扇/蜂鸣器 | `src/hal*.c`、`src/gps.c`、`src/state.c` | 温度 1/100℃、GPS 经纬度 1e-6、里程 0.1km、温度上下限 1/100℃ |
| 温度越界自动开风扇并报警 | `src/state.c` | 高于上限自动开风扇；低于下限只报警不启动风扇；回到阈值内自动解除 |
| 箱门长时间开启报警 | `src/app.c` | 默认 10 秒（可 `--door-timeout` 修改） |
| 平台控制命令 | `src/app.c` | 0x8811/8812/8813/8818/8819 与对应应答 |
| GPS 丢失自动报警 | `src/state.c`、`src/app.c` | 置 bit4 GNSS 故障，LED 切故障图形 |
| 10 页数码管显示、按键 4/6 翻页 | `src/state.c`、`src/app.c` | 超过 10 秒无按键进入每项 3 秒的自动循环 |
| 启动/正常/报警/故障四种 LED 图形 | `src/app.c` | 见下表 |
| 历史轨迹上传 | `src/app.c` | 控制台 `uppath [FILE]`，默认 62 个轨迹点 |
| 断线重连、心跳、位置定时上报 | `src/app.c`、`src/net.c` | 心跳默认 10 秒，位置默认 3 秒 |

### 运行状态指示灯（RGB）定义

| 状态 | 时序 |
|---|---|
| 启动 | 绿灯 200ms，全灭 300ms，执行一次后进入正常状态 |
| 正常 | 绿灯 200ms，全灭 1s，循环 |
| 报警（温度越界/箱门报警/疲劳） | 红100/灭50、红100/灭50、绿100/灭50、绿100/灭50、蓝100/灭50、蓝100/灭50、蓝100/灭350，循环 |
| 故障（无网络/无GPS/未定位） | 红300/灭200、绿300/灭200、蓝300/灭200，循环 |

（Linux 上对应 `/sys/class/leds/led1..led3/brightness`，FS6818B 高电平点亮、FS6818M4 RGB 低电平点亮，代码按板型与 `GEO_LED_ACTIVE_LOW` 处理；PC 模拟层仅记录颜色。）

## 2. 目录结构

```
geo-terminal/
├─ src/
│  ├─ main.c            程序入口
│  ├─ app.c/.h          角色业务、线程、命令、LED 状态机
│  ├─ protocol.c/.h     0x7E 帧、转义、校验、编解码
│  ├─ state.c/.h        温度/门/风扇/GPS/报警/显示状态
│  ├─ gps.c/.h          模拟轨迹 + NMEA-0183 串口 GPS
│  ├─ net.c/.h          TCP 服务端/客户端、断线重连
│  ├─ os.c/.h           Windows/POSIX 兼容线程、时间、互斥锁
│  ├─ hal.c/.h          HAL 抽象与自动选择
│  ├─ hal_sim.c         PC 模拟硬件
│  └─ hal_linux.c       FS6818 板级 Linux 驱动适配
├─ data/
│  └─ route_museum_to_cugb.txt   62 点历史轨迹
├─ tests/
│  ├─ app_harness.py    进程与日志驱动
│  ├─ test_protocol.py  协议编解码单元测试
│  ├─ test_sim_discovery.py  端到端联调验收
│  └─ run_tests.py      一次跑完并输出汇总
├─ results/             调试与验收日志（源码验收证据）
├─ scripts/build_windows.bat
├─ Makefile
└─ README.md
```

## 3. 构建

### Windows（MSVC，已实测）

要求 Visual Studio Build Tools（或 VS 2019/2022）带 C 编译器。批处理会自动用 `vswhere` 查找 Build Tools：

```bat
cd /d D:\实习\geo-terminal
scripts\build_windows.bat
```

产物：`build\geo-term.exe`。

### Linux / 交叉编译

```bash
cd geo-terminal
make clean
make                 # 本机 Linux
make CC=arm-linux-gnueabihf-gcc # 课程 FS6818 交叉编译器（按实际工具链路径调整）
```

Windows 下 `hal_linux.c` 被条件编译跳过，Linux 下自动编入。`-lm` 用于串口 GPS 的里程距离计算。

## 4. 运行与验收

### 4.1 本地模拟（最快）

先启动平台（默认 TCP 服务器）：

```bat
cd /d D:\实习\geo-terminal
build\geo-term.exe --role platform --net server --port 7000
```

另开终端启动终端（默认 TCP 客户端，连接本机平台）：

```bat
cd /d D:\实习\geo-terminal
build\geo-term.exe --role device --net client --host 127.0.0.1 --port 7000
```

无网络纯终端演示：`build\geo-term.exe --role device --net none`。

### 4.2 自动验收测试

```bat
cd /d D:\实习\geo-terminal
C:\Python314\python.exe tests\run_tests.py
```

测试不依赖第三方 Python 包，会在 `results/` 下写出：
- `protocol_device.log`
- `acceptance_device.log` / `acceptance_platform.log`
- `test_summary.txt`

最近一次执行结果（2026-12-25）：

```
PASS test_protocol: 0x0200 encode + 0x8811 decode/ACK
PASS test_sim_discovery: full terminal <-> platform scenario
```

端到端用例覆盖：连接建立、0x0200/心跳/0x8001、阈值下发、温度报警与风扇/蜂鸣器联动、箱门 2 秒长开及平台自动 0x8811、风扇/电话/疲劳控制、62 点 `uppath`、按键 6/10 秒循环、GPS 丢失/恢复与故障 LED。

### 4.3 控制台命令

终端角色：
```
help / ?            帮助
info / status       当前状态
uppath [FILE]       上传历史轨迹（默认 data/route_museum_to_cugb.txt）
sim temp <C>        模拟温度
sim door open|close 模拟箱门
sim gps on|off      模拟 GPS 可用性
sim key <0-9>       注入按键（4 上一页，6 下一页）
net                 网络状态
quit / exit         退出
```

平台角色额外提供：
```
threshold <max> <min>   下发 0x8819 温度阈值
fan on|off              下发 0x8812
phone <号码>             下发 0x8813
alarm on|off             下发 0x8811
fatigue <0|1|2>         下发 0x8818（解除/疲劳/野外超时）
```

## 5. FS6818 板级运行

板级运行使用 `--hal linux --gps serial`，其余参数按现场改：

```bash
./geo-term --role device \
  --net client --host 192.168.1.101 --port 7000 \
  --hal linux \
  --gps serial --gps-port /dev/ttyUSB1 --gps-baud 115200
```

说明：
- 平台需先在 PC 或服务器上以 `--role platform --net server` 运行；终端作为客户端连接。现场平台 IP 换成实际地址。
- `--hal linux` 会自动探测：`/dev/zlg7290` 或 `/dev/zlg72xx` 数码管键盘、`/dev/dht11` 或 `/dev/i2c-2` 上的 LM75 (0x4f)、`/dev/light_E` 箱门、`/dev/beep` 或 `/sys/devices/platform/pwm/pwm.2` 蜂鸣器、`/dev/dc_motor` 或 `/dev/relay` 风扇/执行器、`/sys/class/leds/led1..3` 状态灯。也可用环境变量覆盖：`GEO_TEMP_FILE`、`GEO_KEY_DEVICE`、`GEO_DISPLAY_FILE`、`GEO_DOOR_GPIO`/`GEO_DOOR_VALUE`（`GEO_DOOR_ACTIVE_LOW=1`、`GEO_DOOR_INVERT=1`）、`GEO_FAN_GPIO`/`GEO_FAN_VALUE`、`GEO_BUZZER_GPIO`/`GEO_BUZZER_VALUE`、`GEO_LED_R/G/B_GPIO`/`GEO_LED_R/G/B_VALUE`、`GEO_LED_ACTIVE_LOW=1`、`GEO_GPIO_DIR`、`GEO_LM75_ADDR`；`GEO_LINUX_STRICT=1` 时缺少节点会直接初始化失败。
- 7 段数码管没有小数点，M4 的 zlg72xx 也没有负号；因此数码管显示整数（四舍五入），M4 负值以 `A` 表示，协议与控制台仍保留完整精度。无效温度显示空白。
- 上电后按课程环境加载各驱动模块（`zlg72xx`/`zlg7290`、`light_electric`、`beep`/`relay`/`dc_motor`、`i2c`、`lm75` 等），加载顺序以实验板为准。程序只打开设备节点。
- EC20：先用 AT 口打开 GNSS，再运行本程序。例如 `stty -F /dev/ttyUSB2 115200 raw -echo; printf 'AT+QGPS=1\r' > /dev/ttyUSB2`；NMEA 口通常是 `/dev/ttyUSB1`。蜂窝拨号（`quectel-CM` 或课程 PPP 脚本）完成后，本程序只通过 TCP socket 通信。
- 当前环境没有真实 FS6818 板卡，板级硬件适配已完成代码与驱动接口核对，但**未完成上板实测**；PC 模拟与自动化测试已实测通过。报告与答辩中会如实标注这一点。
- 交叉编译且运行前需确认所编二进制为 ARM、目标系统库匹配；`make test` 需在可运行目标二进制的 Linux 环境执行。

## 6. 协议实现要点

- 帧：`0x7E | 消息头(22B) | 消息体 | BCC(1B) | 0x7E`；消息体属性低 10 位为消息体长度，bit10~12 加密标识均为 0，bit13 分包标识为 0。8 位转义规则始终生效：发送端把 `0x7E→0x7D 0x02`、`0x7D→0x7D 0x01`，接收端校验 BCC 后反转义。
- BCC 为消息头+消息体逐字节异或；帧头/转义字节不计入。
- 流水号按角色独立递增；终端对平台下发 0x8811/8812/8813/8818 回 0x0001，0x8819 只回 0x0019（不再回 0x0001）。
- 平台收到 0x0200/0x0002 回 0x8001；终端支持心跳、位置、报警位/状态位以及 0x01 里程、0xE1 温度附加项。
- `0x8813` 号码为 12 字节 ASCII 补 0；`0x8819` 上下限为有符号 1/100℃ 补码，`0x0019` 当前值取终端实际阈值。
- TCP：平台 server、终端 client；终端断线自动重连。平台断线后终端状态页显示离线并保持重试。
- 历史轨迹：轨迹文件时间按北京时间读入，上报时转 UTC；`0x0200` 时间字段 BCD YYMMDDhhmmss。

## 7. 设计说明与已知限制

1. **线程模型**：主线程读控制台命令，GPS 线程轮询定位，传感器线程每 200ms 采集温度/箱门，显示线程读取并按 4/6 翻页，网络线程收发协议，LED 线程独立驱动图形；状态由互斥锁保护。退出时按线程创建标记回收。
2. **箱门自动报警**：平台侧对终端上报的箱门状态独立计时，超过 `--door-timeout` 自动下发 0x8811；终端收到后置报警位，箱门关闭时由平台下发解除，终端侧同步清除请求。
3. **故障处理**：GPS 不可用/无定位置故障标志与故障 LED；温度采集失败保持最近有效值，连续失败后置无效并显示空白。
4. **真实平台兼容**：仓库内自带平台角色，用于本地验收；教师提供的平台模拟器是 TCP 服务器，本终端可直接作为客户端接入。端口、IP、手机号通过参数配置。
5. **已知限制**：未上真实板卡实测（环境无 FS6818）；串口 GPS 只解析 GGA/RMC，未实现多模/差分协议；未实现注册鉴权（按课程实验约定省略）；数码管精度受 7 段显示限制；模拟测试使用 PC 程序，真实硬件路径以代码接口核对为准。

## 8. 验收材料

- 源码与测试证据：本仓库；`docs/交付说明.md` 为交付与验收入口，`docs/` 保存学生实习日志、学生实习报告、答辩 PPT 与 AI 使用记录，`results/` 保存最后一次自动验收日志。
- GitHub：https://github.com/750279141-code/keshe

## 9. 参考与依据

- 课程材料：`地质勘探版 - 车载定位数据协议_V2.1.docx`、`数据指令_地质勘探版.txt`、`_course_extracted.txt`
- 课程工程与板级样例：`_m4_sample/`、`_rootfs_sample/`
- 课题：课题二（地质样品运输监控终端：采集/显示/报警/联动/平台协议全流程）
