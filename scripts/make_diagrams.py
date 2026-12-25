"""Generate the diagrams used by the report and defense deck."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

FONT_CN = "C:/Windows/Fonts/msyh.ttc"
FONT_CN_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_MONO = "C:/Windows/Fonts/consola.ttf"

NAVY = "#102A43"
NAVY_2 = "#183B56"
TEAL = "#147D73"
TEAL_LIGHT = "#D9F0EA"
ORANGE = "#D97706"
ORANGE_LIGHT = "#FDF0DC"
BLUE = "#2563EB"
BLUE_LIGHT = "#DBEAFE"
GRAY = "#52606D"
GRAY_LIGHT = "#F3F4F6"
BORDER = "#D8D5CD"
CREAM = "#F7F5EF"
WHITE = "#FFFFFF"


def font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_MONO if mono else (FONT_CN_BOLD if bold else FONT_CN)
    return ImageFont.truetype(path, size)


def text_center(draw, box, text, fnt, fill, spacing=8, anchor="mm"):
    x0, y0, x1, y1 = box
    draw.multiline_text(
        ((x0 + x1) / 2, (y0 + y1) / 2),
        text,
        font=fnt,
        fill=fill,
        anchor=anchor,
        align="center",
        spacing=spacing,
    )


def rounded(draw, box, fill, outline=None, radius=26, width=3, shadow=False):
    if shadow:
        x0, y0, x1, y1 = box
        draw.rounded_rectangle(
            (x0 + 6, y0 + 8, x1 + 6, y1 + 8),
            radius=radius,
            fill="#D9D6CE",
        )
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def header(img, title, subtitle):
    draw = ImageDraw.Draw(img)
    w, _ = img.size
    # Vertical navy gradient.
    for y in range(0, 180):
        t = y / 180
        c = tuple(
            round(int(NAVY[i : i + 2], 16) * (1 - t) + int(NAVY_2[i : i + 2], 16) * t)
            for i in (1, 3, 5)
        )
        draw.line((0, y, w, y), fill=c)
    draw.polygon(
        [(w - 460, 0), (w, 0), (w, 180), (w - 250, 180)],
        fill="#1B4D66",
    )
    draw.polygon(
        [(w - 340, 0), (w - 250, 0), (w - 490, 180), (w - 580, 180)],
        fill=TEAL,
    )
    draw.rectangle((0, 176, w, 184), fill=TEAL)
    draw.text((80, 46), title, font=font(54, bold=True), fill=WHITE)
    draw.text((82, 122), subtitle, font=font(25), fill="#B9E3D8")
    draw.text(
        (w - 80, 80),
        "GEO-TERMINAL / 课题二",
        font=font(24, bold=True),
        fill="#BFE7DF",
        anchor="rm",
    )
    return draw


def architecture():
    img = Image.new("RGB", (1800, 1120), CREAM)
    draw = header(img, "终端软件分层架构", "C11 · POSIX Threads · 模拟 / FS6818 双后端")

    layers = [
        (220, 180, "业务层", "APPLICATION", TEAL),
        (430, 190, "服务层", "SERVICE", BLUE),
        (650, 140, "系统层", "OS / COMPAT", ORANGE),
        (820, 210, "硬件层", "HARDWARE", NAVY_2),
    ]
    for y, h, zh, en, color in layers:
        rounded(draw, (60, y, 1740, y + h), fill=WHITE, outline=BORDER, radius=30, shadow=True)
        rounded(draw, (60, y, 250, y + h), fill=color, radius=30)
        # Hide the seam on the right edge of the label.
        draw.rectangle((222, y + 2, 250, y + h - 2), fill=color)
        text_center(draw, (70, y, 240, y + h - 22), zh, font(32, bold=True), WHITE)
        text_center(draw, (70, y + 38, 240, y + h), en, font(15, bold=True), "#DCE9F2")

    # Business cards.
    business = [
        ("终端业务", "采集 · 报警联动 · 10 页显示 · LED 状态"),
        ("平台业务", "监视 · 阈值 / 风扇 / 报警 / 疲劳下发"),
        ("控制台命令", "help · info · uppath · sim · quit"),
    ]
    for i, (title, body) in enumerate(business):
        x = 280 + i * 480
        rounded(draw, (x, 252, x + 440, 390), fill=TEAL_LIGHT, outline="#A8D5CC", radius=22)
        draw.text((x + 26, 270), title, font=font(29, bold=True), fill=NAVY)
        draw.text((x + 26, 320), body, font=font(19), fill=GRAY)
        draw.text((x + 26, 360), "app.c", font=font(16, mono=True), fill=TEAL)

    # Service cards.
    service = [
        ("协议编解码", "7E 帧 / 转义 / BCC\n0x0200 / 0x8819 等", "protocol.c"),
        ("状态与报警", "阈值 / 箱门 / GPS\n报警位与状态位", "state.c"),
        ("GPS / NMEA", "GGA · RMC · 轨迹\n里程累计", "gps.c"),
        ("TCP 网络", "server / client\n断线重连", "net.c"),
    ]
    for i, (title, body, file) in enumerate(service):
        x = 280 + i * 360
        rounded(draw, (x, 460, x + 330, 600), fill=BLUE_LIGHT, outline="#B7CFF8", radius=22)
        draw.text((x + 22, 477), title, font=font(27, bold=True), fill=NAVY)
        draw.multiline_text((x + 22, 522), body, font=font(18), fill=GRAY, spacing=5)
        draw.text((x + 22, 575), file, font=font(15, mono=True), fill=BLUE)

    # OS cards.
    os_items = ["线程生命周期", "互斥锁", "毫秒定时", "跨平台时间"]
    for i, item in enumerate(os_items):
        x = 290 + i * 350
        rounded(draw, (x, 690, x + 320, 758), fill=ORANGE_LIGHT, outline="#F1C68A", radius=18)
        text_center(draw, (x, 690, x + 320, 758), item, font(23, bold=True), NAVY)

    # Hardware cards.
    cards = [
        ("HAL 抽象层", "hal.h / hal.c\n统一设备接口、自动选择后端", "HAL"),
        ("模拟硬件", "hal_sim.c\n温度 / 箱门 / 按键 / LED / 蜂鸣器", "SIM"),
        ("FS6818 Linux", "hal_linux.c\nLED / 数码管 / ZLG / DHT11 / LM75", "BOARD"),
    ]
    for i, (title, body, tag) in enumerate(cards):
        x = 280 + i * 480
        rounded(draw, (x, 852, x + 440, 1000), fill="#EEF2F7", outline="#CBD5E1", radius=22)
        draw.text((x + 26, 870), title, font=font(28, bold=True), fill=NAVY)
        draw.multiline_text((x + 26, 918), body, font=font(17), fill=GRAY, spacing=5)
        draw.text((x + 360, 996), tag, font=font(16, bold=True), fill=NAVY_2, anchor="rs")

    draw.text(
        (60, 1058),
        "主线程：控制台输入    |    子线程：传感器 / GPS / 显示 / LED / 网络",
        font=font(22),
        fill=GRAY,
    )
    img.save(OUT / "architecture.png")


def protocol():
    img = Image.new("RGB", (1800, 1160), CREAM)
    draw = header(img, "V2.1 协议帧与 0x0200 位置消息", "帧头 / 消息头 / 消息体 / BCC / 帧尾")

    # Complete frame.
    draw.text((80, 215), "完整帧", font=font(27, bold=True), fill=NAVY)
    x, y, h = 120, 260, 108
    segments = [
        (100, "帧头", "7E", NAVY),
        (430, "消息头", "22 B", BLUE),
        (620, "消息体", "N B", TEAL),
        (160, "BCC", "1 B", ORANGE),
        (100, "帧尾", "7E", NAVY),
    ]
    for width, name, size, color in segments:
        rounded(draw, (x, y, x + width - 6, y + h), fill=color, radius=18)
        text_center(draw, (x, y, x + width - 6, y + 70), name, font(22, bold=True), WHITE)
        text_center(draw, (x, y + 52, x + width - 6, y + h + 4), size, font(19), "#E8F1F8")
        x += width

    # Header fields.
    draw.text((80, 410), "消息头（固定 22 字节）", font=font(27, bold=True), fill=NAVY)
    x, y, h = 80, 456, 96
    fields = [
        (160, "消息 ID", "2 B"),
        (230, "消息体属性", "2 B"),
        (260, "终端手机号", "6 B BCD"),
        (260, "终端 ID", "6 B BCD"),
        (160, "流水号", "2 B"),
        (260, "分包字段", "4 B"),
    ]
    for i, (width, name, size) in enumerate(fields):
        color = BLUE_LIGHT if i % 2 == 0 else "#EAF2FF"
        rounded(draw, (x, y, x + width - 4, y + h), fill=color, outline="#B7CFF8", radius=15)
        text_center(draw, (x, y, x + width - 4, y + 58), name, font(18, bold=True), NAVY)
        text_center(draw, (x, y + 48, x + width - 4, y + h), size, font(18), BLUE)
        x += width
    draw.text(
        (80, 572),
        "消息体属性：低 10 位为长度；bit10~12 加密=0，bit13 分包=0。多字节字段大端序。",
        font=font(21),
        fill=GRAY,
    )

    # Position body.
    draw.text((80, 650), "0x0200 位置消息体：固定 28 字节 + 可选 TLV", font=font(27, bold=True), fill=NAVY)
    x, y, h = 80, 696, 88
    pos_fields = [
        (150, "报警", "4 B"),
        (150, "状态", "4 B"),
        (160, "纬度", "4 B"),
        (160, "经度", "4 B"),
        (140, "海拔", "2 B"),
        (140, "速度", "2 B"),
        (150, "方向", "2 B"),
        (220, "UTC 时间", "6 B BCD"),
    ]
    for i, (width, name, size) in enumerate(pos_fields):
        color = TEAL_LIGHT if i % 2 == 0 else "#E7F6F2"
        rounded(draw, (x, y, x + width - 4, y + h), fill=color, outline="#A8D5CC", radius=14)
        text_center(draw, (x, y, x + width - 4, y + 54), name, font(18, bold=True), NAVY)
        text_center(draw, (x, y + 44, x + width - 4, y + h), size, font(17), TEAL)
        x += width

    # TLV boxes.
    rounded(draw, (80, 812, 820, 920), fill=WHITE, outline=BORDER, radius=20)
    draw.text((105, 830), "TLV 0x01 · 4 B · 累计里程", font=font(22, bold=True), fill=NAVY)
    draw.text((105, 874), "单位 0.1 km，大端无符号整数", font=font(19), fill=GRAY)
    rounded(draw, (880, 812, 1720, 920), fill=WHITE, outline=BORDER, radius=20)
    draw.text((905, 830), "TLV 0xE1 · 2 B · 温度", font=font(22, bold=True), fill=NAVY)
    draw.text((905, 874), "单位 1/100 ℃，16 位有符号补码", font=font(19), fill=GRAY)

    # Bottom rule cards.
    rules = [
        ("帧定界与转义", "0x7E → 7D 02\n0x7D → 7D 01"),
        ("BCC 校验", "消息头 XOR 消息体\n帧头 / 转义字节不参与"),
        ("业务角色", "平台 = TCP Server\n终端 = TCP Client"),
    ]
    for i, (title, body) in enumerate(rules):
        x = 80 + i * 570
        rounded(draw, (x, 958, x + 530, 1096), fill="#F0F4F8", outline="#CBD5E1", radius=20)
        draw.text((x + 26, 976), title, font=font(24, bold=True), fill=NAVY)
        draw.multiline_text((x + 26, 1024), body, font=font(20), fill=GRAY, spacing=7)

    img.save(OUT / "protocol_frame.png")


def deployment():
    img = Image.new("RGB", (1800, 1080), CREAM)
    draw = header(img, "部署拓扑与数据流", "FS6818 终端 —— 4G —— 监控平台")

    # Terminal container.
    rounded(draw, (70, 245, 640, 900), fill=WHITE, outline=BORDER, radius=28, shadow=True)
    rounded(draw, (70, 245, 640, 335), fill=TEAL, radius=28)
    draw.rectangle((82, 300, 628, 335), fill=TEAL)
    draw.text((100, 268), "地质样品运输终端", font=font(30, bold=True), fill=WHITE)
    draw.text((100, 356), "FS6818 / FS6818M4 · Linux", font=font(21), fill=GRAY)

    cards = [
        ("温度", "DHT11 / LM75"),
        ("箱门", "光电开关"),
        ("风扇 / 蜂鸣器", "直流电机 / PWM"),
        ("LED / 数码管", "按键 4 / 6"),
        ("GPS", "NMEA-0183"),
        ("4G", "EC20"),
    ]
    for i, (name, detail) in enumerate(cards):
        col, row = i % 2, i // 2
        x = 105 + col * 270
        y = 410 + row * 135
        rounded(draw, (x, y, x + 250, y + 108), fill="#F1F7F5", outline="#BCDDD5", radius=18)
        draw.text((x + 18, y + 17), name, font=font(22, bold=True), fill=NAVY)
        draw.text((x + 18, y + 59), detail, font=font(17), fill=GRAY)

    # Server container.
    rounded(draw, (1145, 245, 1740, 900), fill=WHITE, outline=BORDER, radius=28, shadow=True)
    rounded(draw, (1145, 245, 1740, 335), fill=NAVY, radius=28)
    draw.rectangle((1157, 300, 1728, 335), fill=NAVY)
    draw.text((1170, 268), "监控平台", font=font(30, bold=True), fill=WHITE)
    draw.text((1170, 356), "geo-term --role platform · TCP Server", font=font(19), fill=GRAY)

    bullets = [
        ("监听 7000", "接收终端连接"),
        ("状态机", "实时温区 / 箱门 / 报警"),
        ("指令下发", "0x8811 / 8812 / 8813 / 8818 / 8819"),
        ("轨迹回放", "0x0200 位置序列"),
    ]
    for i, (title, body) in enumerate(bullets):
        y = 410 + i * 118
        rounded(draw, (1180, y, 1705, y + 92), fill="#F1F5F9", outline="#D6DEE8", radius=16)
        draw.text((1202, y + 14), title, font=font(23, bold=True), fill=NAVY)
        draw.text((1202, y + 51), body, font=font(18), fill=GRAY)

    # Network cloud.
    draw.ellipse((760, 360, 1030, 600), fill="#E8F3FF", outline="#9FC5EE", width=3)
    draw.ellipse((720, 430, 820, 540), fill="#E8F3FF", outline="#9FC5EE", width=3)
    draw.ellipse((980, 400, 1080, 510), fill="#E8F3FF", outline="#9FC5EE", width=3)
    draw.text((795, 440), "4G 蜂窝网络", font=font(29, bold=True), fill=NAVY)
    draw.text((810, 500), "TCP / 端口 7000", font=font(20), fill=BLUE)

    # Up / down arrows.
    draw.line((650, 540, 720, 540), fill=TEAL, width=8)
    draw.polygon([(720, 540), (690, 520), (690, 560)], fill=TEAL)
    draw.line((1082, 540, 1130, 540), fill=TEAL, width=8)
    draw.polygon([(1130, 540), (1100, 520), (1100, 560)], fill=TEAL)

    draw.line((1130, 680, 1050, 680), fill=ORANGE, width=8)
    draw.polygon([(1050, 680), (1080, 660), (1080, 700)], fill=ORANGE)
    draw.line((720, 680, 650, 680), fill=ORANGE, width=8)
    draw.polygon([(650, 680), (680, 660), (680, 700)], fill=ORANGE)

    draw.text((700, 586), "0x0200 / 0x0002", font=font(20, bold=True), fill=TEAL)
    draw.text((720, 708), "0x8811~0x8819 / 0x8001", font=font(20, bold=True), fill=ORANGE)

    # Startup sequence.
    rounded(draw, (70, 944, 1740, 1038), fill="#EDE9DF", outline="#D5CFC2", radius=22)
    draw.text((100, 962), "启动链路", font=font(22, bold=True), fill=NAVY)
    seq = "加载驱动 → 启动程序 → 连接平台 → 位置 / 心跳 → 采集 / 联动 → 历史轨迹"
    draw.text((230, 965), seq, font=font(22), fill=GRAY)

    img.save(OUT / "deployment.png")


def cover_banner():
    img = Image.new("RGB", (1800, 760), NAVY)
    draw = ImageDraw.Draw(img)
    for y in range(760):
        t = y / 760
        c = tuple(
            round(int(NAVY[i : i + 2], 16) * (1 - t) + int("#173B56"[i : i + 2], 16) * t)
            for i in (1, 3, 5)
        )
        draw.line((0, y, 1800, y), fill=c)

    # Decorative route map on the right.
    for gx in range(980, 1801, 80):
        draw.line((gx, 0, gx, 760), fill="#21445E", width=1)
    for gy in range(0, 761, 80):
        draw.line((980, gy, 1800, gy), fill="#21445E", width=1)
    route = [
        (1020, 520), (1080, 455), (1140, 490), (1190, 360), (1280, 395),
        (1335, 290), (1400, 330), (1470, 210), (1560, 255), (1620, 160),
        (1690, 205), (1735, 120),
    ]
    draw.line(route, fill="#57C7B7", width=10, joint="curve")
    for i, (px, py) in enumerate(route):
        r = 15 if i in (0, len(route) - 1) else 9
        color = "#F59E0B" if i == len(route) - 1 else "#D9F0EA"
        draw.ellipse((px - r, py - r, px + r, py + r), fill=color)
    draw.text((1030, 590), "N 38.04°", font=font(24, mono=True), fill="#8FC9C1")
    draw.text((1030, 628), "E 114.52°", font=font(24, mono=True), fill="#8FC9C1")
    draw.text((1480, 600), "ROUTE 62", font=font(20, mono=True), fill="#7FB3AD")

    draw.text((86, 64), "PRODUCTION PRACTICE REPORT", font=font(24, bold=True), fill="#86C9C0")
    draw.text((88, 118), "2026/2027-1学期 · 23级计科（校企）嵌入式方向", font=font(25), fill="#DCE9F2")
    draw.text((82, 180), "生产实习报告", font=font(86, bold=True), fill=WHITE)
    draw.rounded_rectangle((88, 310, 268, 370), radius=30, fill=ORANGE)
    text_center(draw, (88, 310, 268, 370), "课题二", font(28, bold=True), WHITE)
    draw.text((88, 398), "地质样品运输监控终端", font=font(54, bold=True), fill=WHITE)
    draw.text((90, 485), "采集  ·  显示  ·  报警联动  ·  4G / 协议  ·  平台监控", font=font(26), fill="#A9D8D1")
    draw.line((90, 570, 700, 570), fill="#2A6372", width=3)
    draw.text((90, 610), "GEO-TERMINAL", font=font(34, bold=True), fill="#E6F4F0")
    draw.text((90, 665), "2026.12  ·  C11 / POSIX Threads / FS6818", font=font(21), fill="#91B9BA")
    img.save(OUT / "cover_banner.png")


def console_evidence():
    lines = [
        ("[15:16:50] INFO  角色=device HAL=sim GPS=sim 网络=client", "#B9D8D2"),
        ("[15:16:50] INFO  键盘：4 上一页，6 下一页；10秒无按键后自动循环显示", "#B9D8D2"),
        ("[15:16:50] INFO  NET connected to 127.0.0.1:51587", "#7FE0C4"),
        ("[15:16:50] INFO  TX 0x0200 Position seq=1 body=38", "#8EC5FF"),
        ("[15:16:50] INFO  RX 0x8001 PlatformAck seq=1 body=5", "#8EC5FF"),
        ("[15:16:51] WARN  温度越界报警: 20.00C，范围[-5.00, 15.00]C", "#FFC857"),
        ("[15:16:51] INFO  LED图形切换: 报警(红红绿绿蓝蓝蓝)", "#FFC857"),
        ("[15:16:51] INFO  风扇=开 (自动=是 手动=否) 蜂鸣器=响", "#B9D8D2"),
        ("[15:16:54] INFO  平台控制: 箱门报警=开", "#B9D8D2"),
        ("[15:16:58] INFO  历史轨迹上传结束: 成功=62 解析=62", "#7FE0C4"),
        ("[15:17:08] INFO  GPS 模块不可用", "#FF9A8B"),
        ("[15:17:08] INFO  LED图形切换: 故障(无网/无GPS)", "#FF9A8B"),
        ("[15:17:08] INFO  GPS 模块恢复可用", "#7FE0C4"),
    ]
    img = Image.new("RGB", (1800, 1060), "#0B1621")
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, 1800, 12), fill="#2CAF9F")
    draw.text((74, 54), "AUTOMATED ACCEPTANCE", font=font(25, bold=True), fill="#7FE0C4")
    draw.text((74, 98), "终端 <-> 平台  ·  TCP 127.0.0.1  ·  自动验收日志节选", font=font(27, bold=True), fill=WHITE)
    draw.rounded_rectangle((1250, 42, 1726, 112), radius=20, fill="#143B35", outline="#2CAF9F", width=2)
    text_center(draw, (1250, 42, 1726, 112), "PASS  2 / 2  ·  62 POINTS", font(22, bold=True), "#8DF0D5")
    draw.line((74, 158, 1726, 158), fill="#244252", width=2)
    y = 188
    for text, color in lines:
        draw.text((74, y), text, font=font(22), fill=color)
        y += 52
    draw.line((74, 890, 1726, 890), fill="#244252", width=2)
    draw.text((74, 920), "PASS test_protocol: 0x0200 encode + 0x8811 decode/ACK", font=font(23, mono=True), fill="#8DF0D5")
    draw.text((74, 962), "PASS test_sim_discovery: full terminal <-> platform scenario", font=font(23, mono=True), fill="#8DF0D5")
    draw.text((1290, 923), "2026-12-25", font=font(22, mono=True), fill="#6F8797")
    img.save(OUT / "console_evidence.png")


def main():
    architecture()
    protocol()
    deployment()
    cover_banner()
    console_evidence()
    print("generated:", ", ".join(p.name for p in sorted(OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
