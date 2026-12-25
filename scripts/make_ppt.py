# -*- coding: utf-8 -*-
"""Generate the defense presentation for 课题二.

Run with the bundled Python (python-pptx is installed there).
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "assets"
OUT = ROOT / "docs" / "答辩PPT_课题二.pptx"

# 16:9 deck
SW, SH = 13.333, 7.5

NAVY = RGBColor(0x0B, 0x1F, 0x3A)
NAVY2 = RGBColor(0x13, 0x35, 0x55)
INK = RGBColor(0x17, 0x2A, 0x3A)
MUTED = RGBColor(0x62, 0x72, 0x82)
TEAL = RGBColor(0x1F, 0xAE, 0x9A)
TEAL_DK = RGBColor(0x0F, 0x7F, 0x73)
GREEN = RGBColor(0x2F, 0xB1, 0x8B)
ORANGE = RGBColor(0xF3, 0x9C, 0x12)
RED = RGBColor(0xD9, 0x4C, 0x4C)
BLUE = RGBColor(0x2F, 0x6F, 0xED)
PURPLE = RGBColor(0x7C, 0x5C, 0xD6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xF5, 0xF8, 0xFB)
LIGHT2 = RGBColor(0xEC, 0xF5, 0xF3)
PALE_ORANGE = RGBColor(0xFF, 0xF4, 0xE0)
PALE_RED = RGBColor(0xFD, 0xEC, 0xEC)
PALE_BLUE = RGBColor(0xEB, 0xF2, 0xFF)
PALE_PURPLE = RGBColor(0xF1, 0xEC, 0xFB)
LINE = RGBColor(0xD9, 0xE2, 0xEA)
SOFT = RGBColor(0x8A, 0x9A, 0xAA)

HEAD_FONT = "Microsoft YaHei"
BODY_FONT = "Microsoft YaHei"
MONO = "Consolas"


def rgb(hex_str):
    hex_str = hex_str.lstrip("#")
    return RGBColor(int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))


def set_run_font(run, size=16, color=INK, bold=False, italic=False, name=BODY_FONT):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        node = rpr.find(qn(tag))
        if node is None:
            node = OxmlElement(tag)
            rpr.append(node)
        node.set("typeface", name)


def add_text(slide, x, y, w, h, text, size=16, color=INK, bold=False,
             align=PP_ALIGN.LEFT, font=BODY_FONT, anchor=MSO_ANCHOR.TOP,
             margin=0, italic=False, spacing=1.0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    p.line_spacing = spacing
    r = p.add_run()
    r.text = text
    set_run_font(r, size=size, color=color, bold=bold, italic=italic, name=font)
    return box


def add_rich_text(slide, x, y, w, h, parts, size=16, color=INK,
                  align=PP_ALIGN.LEFT, font=BODY_FONT, anchor=MSO_ANCHOR.TOP,
                  spacing=1.0, after=0, margin=0):
    """parts: list of (text, dict(bold=..., color=..., size=..., font=...)) per paragraph."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    for i, part in enumerate(parts):
        if isinstance(part, str):
            text, opts = part, {}
        else:
            text, opts = part
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = opts.get("align", align)
        p.space_before = Pt(0)
        p.space_after = Pt(opts.get("after", after))
        p.line_spacing = opts.get("spacing", spacing)
        r = p.add_run()
        r.text = text
        set_run_font(
            r,
            size=opts.get("size", size),
            color=opts.get("color", color),
            bold=opts.get("bold", False),
            italic=opts.get("italic", False),
            name=opts.get("font", font),
        )
    return box


def add_bullets(slide, x, y, w, h, items, size=15.5, color=INK,
                bullet_color=TEAL, after=8, spacing=1.12, bullet="•  ",
                font=BODY_FONT, anchor=MSO_ANCHOR.TOP, margin=0):
    """items: list of (label, rest) or str. label is bold."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    for i, item in enumerate(items):
        if isinstance(item, tuple):
            label, rest = item
        else:
            label, rest = None, item
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_before = Pt(0)
        p.space_after = Pt(after)
        p.line_spacing = spacing
        p.level = 0
        rb = p.add_run()
        rb.text = bullet
        set_run_font(rb, size=size, color=bullet_color, bold=True, name=font)
        if label:
            r = p.add_run()
            r.text = label
            set_run_font(r, size=size, color=color, bold=True, name=font)
        r2 = p.add_run()
        r2.text = rest
        set_run_font(r2, size=size, color=color, bold=False, name=font)
    return box


def add_rect(slide, x, y, w, h, fill=None, line=None, radius=False,
             line_width=1.0, transparency=0):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.shadow.inherit = False
    if radius:
        try:
            shape.adjustments[0] = 0.08
        except Exception:
            pass
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_width)
    if transparency:
        shape.fill.transparency = transparency
    return shape


def add_line(slide, x1, y1, x2, y2, color=LINE, width=1.0):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                    Inches(x2), Inches(y2))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    return ln


def add_circle(slide, x, y, d, fill, text=None, size=12, color=WHITE):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    shape.shadow.inherit = False
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    if text is not None:
        tf = shape.text_frame
        tf.clear()
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = 0
        tf.margin_right = 0
        tf.margin_top = 0
        tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = text
        set_run_font(r, size=size, color=color, bold=True)
    return shape


def add_card(slide, x, y, w, h, fill=WHITE, line=LINE, radius=True):
    return add_rect(slide, x, y, w, h, fill=fill, line=line, radius=radius,
                    line_width=0.8)


def add_header(slide, number, kicker, title, dark=False):
    fg = WHITE if dark else INK
    muted = RGBColor(0xA9, 0xC1, 0xD4) if dark else MUTED
    accent = ORANGE if dark else TEAL
    add_rect(slide, 0.55, 0.56, 0.08, 0.38, fill=accent)
    add_text(slide, 0.78, 0.34, 10.8, 0.3, kicker, size=10, color=TEAL if not dark else accent,
             bold=True)
    add_text(slide, 0.78, 0.58, 11.5, 0.6, title, size=27, color=fg, bold=True)
    add_line(slide, 0.55, 1.19, 12.78, 1.19, color=RGBColor(0x2B, 0x4C, 0x68) if dark else LINE,
             width=0.8)
    if not dark:
        # tiny slide number, right aligned
        add_text(slide, 11.8, 7.08, 0.95, 0.25, f"{number:02d} / 15", size=9, color=SOFT,
                 align=PP_ALIGN.RIGHT)
        add_text(slide, 0.55, 7.08, 7.5, 0.25, "生产实习答辩 · 2026.12", size=9, color=SOFT)


def add_section_tag(slide, x, y, text, color=TEAL, fill=LIGHT2):
    w = max(0.85, 0.14 * len(text) + 0.25)
    add_rect(slide, x, y, w, 0.31, fill=fill, line=None, radius=True)
    add_text(slide, x + 0.12, y + 0.055, w - 0.1, 0.22, text, size=9.5, color=color, bold=True)


def add_pill(slide, x, y, w, text, fill, color=WHITE, size=10.5, bold=True):
    add_rect(slide, x, y, w, 0.31, fill=fill, line=None, radius=True)
    add_text(slide, x + 0.1, y + 0.045, w - 0.15, 0.24, text, size=size, color=color,
             bold=bold, align=PP_ALIGN.CENTER)


def add_table(slide, x, y, w, h, rows, col_widths=None, font_size=12,
              header_fill=NAVY, first_col_bold=True, header_size=11.5,
              row_height=None, align=PP_ALIGN.LEFT):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                   Inches(w), Inches(h))
    table = shape.table
    table.first_row = True
    table.horz_banding = False
    if col_widths:
        total = sum(col_widths)
        for idx, cw in enumerate(col_widths):
            table.columns[idx].width = Inches(w * cw / total)
    if row_height:
        for idx, rh in enumerate(row_height):
            if idx < len(table.rows):
                table.rows[idx].height = Inches(rh)
    for r_idx, row in enumerate(rows):
        for c_idx, text in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.025)
            cell.margin_bottom = Inches(0.025)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = header_fill
            else:
                cell.fill.fore_color.rgb = LIGHT if r_idx % 2 == 1 else WHITE
            tf = cell.text_frame
            tf.clear()
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c_idx == 0 else align
            p.space_before = Pt(0)
            p.space_after = Pt(0)
            p.line_spacing = 1.0
            r = p.add_run()
            r.text = str(text)
            set_run_font(
                r,
                size=header_size if r_idx == 0 else font_size,
                color=WHITE if r_idx == 0 else INK,
                bold=True if (r_idx == 0 or (c_idx == 0 and first_col_bold)) else False,
            )
    return table


def add_picture_fit(slide, path, x, y, w, h):
    from PIL import Image
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    draw_w, draw_h = iw * scale, ih * scale
    px = x + (w - draw_w) / 2
    py = y + (h - draw_h) / 2
    return slide.shapes.add_picture(str(path), Inches(px), Inches(py),
                                    width=Inches(draw_w), height=Inches(draw_h))


prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
prs.core_properties.title = "地质样品运输监控终端（课题二）生产实习答辩"
prs.core_properties.author = "陈XX"
prs.core_properties.subject = "2026/2027-1学期 23级计科（校企）嵌入式方向生产实习"
prs.core_properties.keywords = "嵌入式 Linux, 协议 V2.1, FS6818, GPS, 多线程, TCP"

BLANK = prs.slide_layouts[6]


def new_slide():
    slide = prs.slides.add_slide(BLANK)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = LIGHT
    return slide


def dark_slide():
    slide = prs.slides.add_slide(BLANK)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = NAVY
    return slide


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ---------------------------------------------------------------- slide 1
s = dark_slide()
# subtle decoration
add_circle(s, 10.65, -1.55, 4.4, RGBColor(0x12, 0x31, 0x50))
add_circle(s, 11.75, 4.95, 1.2, RGBColor(0x17, 0x3A, 0x5B))
# route line
pts = [(8.05, 5.45), (8.75, 4.55), (9.55, 4.95), (10.25, 3.9),
       (11.02, 4.25), (11.7, 3.15), (12.48, 2.35)]
for a, b in zip(pts, pts[1:]):
    add_line(s, a[0], a[1], b[0], b[1], color=RGBColor(0x2C, 0x9F, 0x93), width=2.2)
for i, (px, py) in enumerate(pts):
    add_circle(s, px - 0.055, py - 0.055, 0.11, TEAL if i < len(pts) - 1 else ORANGE)
add_text(s, 8.15, 5.75, 4.2, 0.25, "ROUTE 62  ·  N 38.04°  E 114.52°", size=9,
         color=RGBColor(0x9A, 0xB5, 0xC6))
add_text(s, 0.72, 0.52, 8.0, 0.3, "2026/2027-1 学期 · 23 级计科（校企）嵌入式方向",
         size=11, color=RGBColor(0xC9, 0xDC, 0xE7))
# badge
add_rect(s, 0.72, 1.37, 2.0, 0.38, fill=ORANGE, radius=True)
add_text(s, 0.85, 1.44, 1.8, 0.24, "生产实习答辩 · 课题二", size=10.5, color=WHITE, bold=True)
add_text(s, 0.72, 1.96, 8.1, 0.9, "地质样品运输监控终端", size=40, color=WHITE, bold=True)
add_text(s, 0.75, 2.88, 7.7, 0.55, "终端采集 · 本地报警联动 · 4G/GPS · 协议 V2.1",
         size=16.5, color=RGBColor(0xB9, 0xD9, 0xD4))
add_line(s, 0.75, 3.62, 7.35, 3.62, color=RGBColor(0x2B, 0x4E, 0x69), width=1.0)
add_text(s, 0.75, 3.85, 7.35, 0.8,
         "从一块温度传感器到一条可追溯的运输监控链：\n采集、显示、联动、协议、平台与证据，一条闭环跑通。",
         size=15, color=RGBColor(0xD9, 0xE4, 0xEC), spacing=1.18)
# bottom info
add_text(s, 0.75, 6.32, 8.0, 0.28, "汇报人：陈XX", size=12.5, color=WHITE, bold=True)
add_text(s, 3.05, 6.32, 4.0, 0.28, "指导教师：________", size=12.5, color=RGBColor(0xC9, 0xDC, 0xE7))
add_text(s, 7.75, 6.32, 4.0, 0.28, "2026.12.25", size=12.5, color=RGBColor(0xC9, 0xDC, 0xE7))
add_text(s, 0.75, 6.88, 8.0, 0.26, "C11 · POSIX Threads · FS6818 · TCP · GPS · NMEA-0183",
         size=9.5, color=RGBColor(0x8F, 0xAD, 0xC1))
notes(s, "开场控制在 30 秒：说明课题是终端与平台两端，重点在可运行、可验证、可说明边界。先让评委知道整套东西不是只画出框图，而是有成套源码、测试和日志。")

# ---------------------------------------------------------------- slide 2
s = new_slide()
add_header(s, 2, "CONTENTS / 汇报提纲", "从需求到证据，回答三个问题")
add_text(s, 0.58, 1.37, 12.2, 0.32, "做什么  ·  怎么做  ·  如何证明", size=13, color=MUTED)
items = [
    ("01", "背景与目标", "样品运输为什么需要监控终端"),
    ("02", "需求与协议", "传感器、执行器、显示与 V2.1 消息"),
    ("03", "系统设计", "四层架构、线程模型与共享状态"),
    ("04", "关键实现", "协议编解码、状态机、GPS 与板级适配"),
    ("05", "测试与运行", "协议单测、端到端联调与日志证据"),
    ("06", "总结与反思", "交付边界、不足与下一步"),
]
for i, (num, title, sub) in enumerate(items):
    col = i % 2
    row = i // 2
    x = 0.6 + col * 6.25
    y = 1.85 + row * 1.55
    add_card(s, x, y, 5.95, 1.25)
    add_circle(s, x + 0.28, y + 0.35, 0.55, TEAL if i % 3 != 1 else ORANGE, num, size=12)
    add_text(s, x + 1.0, y + 0.25, 4.6, 0.35, title, size=18, color=INK, bold=True)
    add_text(s, x + 1.0, y + 0.67, 4.6, 0.3, sub, size=11.5, color=MUTED)
add_text(s, 0.6, 6.65, 11.8, 0.25,
         "讲述顺序：先给背景，再给设计依据，最后用真实运行日志收束。", size=11, color=MUTED)
notes(s, "这一页不讲技术细节。告诉评委：我会按‘问题—约束—设计—证据’的顺序，最后主动说明哪些没有做，避免把模拟验收当成实板验收。")

# ---------------------------------------------------------------- slide 3
s = new_slide()
add_header(s, 3, "01 / 背景与目标", "运输监控需要一条可信链路")
add_section_tag(s, 0.58, 1.35, "场景问题", color=TEAL_DK, fill=LIGHT2)
add_section_tag(s, 7.1, 1.35, "课题二目标", color=BLUE, fill=PALE_BLUE)
problems = [
    ("温度不可见", "越界不能及时发现；运输途中的温度环境缺少连续记录。", PALE_ORANGE, ORANGE),
    ("箱门难追溯", "开门是正常作业还是异常，需要状态与事件两层信息。", PALE_RED, RED),
    ("位置与轨迹缺证据", "事后无法还原路线、停车点和运输过程。", PALE_BLUE, BLUE),
]
for i, (h, body, fill, accent) in enumerate(problems):
    y = 1.82 + i * 1.28
    add_card(s, 0.6, y, 6.1, 1.05, fill=fill, line=None)
    add_rect(s, 0.6, y, 0.09, 1.05, fill=accent)
    add_text(s, 0.88, y + 0.18, 5.5, 0.28, h, size=16, color=INK, bold=True)
    add_text(s, 0.88, y + 0.53, 5.6, 0.42, body, size=11.5, color=RGBColor(0x46, 0x55, 0x62),
             spacing=1.05)
# right goals
goals = [
    ("采集", " 温度、箱门、GPS、网络状态"),
    ("显示", " 10 页数码管、4/6 翻页、10 秒自动轮播"),
    ("联动", " 蜂鸣器报警、风扇联动、平台门开告警"),
    ("追溯", " 位置 / 心跳 / 历史轨迹 / 状态位"),
]
add_bullets(s, 7.12, 1.82, 5.4, 2.8, goals, size=14.5, color=INK, after=8, spacing=1.08)
# small callout to balance the right column
add_card(s, 7.12, 4.25, 5.4, 1.3, fill=WHITE, line=LINE)
add_rect(s, 7.12, 4.25, 0.08, 1.3, fill=TEAL)
add_text(s, 7.38, 4.38, 4.9, 0.28, "一条链路由三类证据组成", size=12.5, color=TEAL_DK, bold=True)
add_text(s, 7.38, 4.73, 4.85, 0.66,
         "温度 / 箱门状态 → 本地报警联动\n位置 / 时间 → 平台轨迹与回放", size=11.2,
         color=INK, spacing=1.12)
# KPI strip
kpis = [("3s", "位置上报"), ("10s", "心跳"), ("10", "显示页"), ("4", "LED 状态图形")]
for i, (num, label) in enumerate(kpis):
    x = 0.6 + i * 3.04
    add_card(s, x, 5.95, 2.8, 0.92)
    add_text(s, x + 0.22, 6.08, 1.0, 0.42, num, size=23, color=TEAL_DK, bold=True)
    add_text(s, x + 1.2, 6.18, 1.45, 0.25, label, size=10.5, color=MUTED)
notes(s, "背景不用铺得太长。强调三件事：运输链上有温控、门状态和位置三类关键数据；这三类数据要形成闭环；本地必须能报警，平台必须能看见和干预。")

# ---------------------------------------------------------------- slide 4
s = new_slide()
add_header(s, 4, "02 / 需求与协议", "需求矩阵：课程要求都有落点")
rows = [
    ["类别", "课程要求", "实现位置"],
    ["采集", "温度、箱门、GPS、网络状态周期采集", "hal_sim / hal_linux / gps / state"],
    ["显示", "10 页数码管；4/6 翻页；10 秒无按键自动轮播", "display_thread / state_display_text"],
    ["联动", "超温 → 蜂鸣 + 风扇；低温只报警；平台门开超时告警", "state_recompute / led_thread"],
    ["控制", "0x8811 / 0x8812 / 0x8813 / 0x8818 / 0x8819 及应答", "app_handle_device_frame"],
    ["协议", "7E 帧、22B 头、BCC、BCD、0x0200 / 0x0002", "protocol.c / net.c"],
    ["轨迹", "uppath 历史轨迹逐点上报，适配 62 点文件", "gps / app_send_position"],
    ["可靠", "断网重连、帧边界、超时、报警位与状态位", "net / app / state"],
]
add_table(s, 0.55, 1.42, 12.2, 4.78, rows, col_widths=[1.25, 5.85, 5.1],
          font_size=11.5, header_size=11.5, row_height=[0.48, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62])
add_text(s, 0.6, 6.38, 12.1, 0.28,
         "平台是 TCP server，终端是 TCP client；连接后直接上报 0x0200，省略注册 / 鉴权。",
         size=11.5, color=MUTED)
add_text(s, 0.6, 6.75, 12.1, 0.25,
         "所有命令都落到 app.c；所有状态都在 state.c 统一计算，避免多处各自维护标志位。",
         size=10.5, color=SOFT)
notes(s, "这一页对课程任务书逐项回应。强调实现不是散落在各处的 if-else，而是采集、状态、协议、应用分层：温度/门/风扇/报警都汇总到 state，再由 app 统一决定发什么消息。")

# ---------------------------------------------------------------- slide 5
s = new_slide()
add_header(s, 5, "02 / 协议 V2.1", "一帧、22 字节头、一套编解码规则")
add_picture_fit(s, ASSETS / "protocol_frame.png", 0.45, 1.33, 8.85, 5.62)
add_card(s, 9.5, 1.38, 3.25, 5.3, fill=WHITE, line=LINE)
add_text(s, 9.72, 1.55, 2.8, 0.3, "关键约束", size=16, color=TEAL_DK, bold=True)
items = [
    ("7E 转义", "：7E→7D02，7D→7D01"),
    ("BCC", "：消息头 + 消息体逐字节异或"),
    ("大端 + BCD", "：手机号、ID、UTC 都按 BCD 处理"),
    ("角色", "：平台 server，终端 client"),
    ("应答", "：0x8819→0x0019；其余控制→0x0001"),
]
add_bullets(s, 9.7, 1.98, 2.85, 3.7, items, size=10.8, after=6, spacing=1.06)
add_text(s, 9.72, 4.18, 2.8, 0.26, "调试记录", size=12, color=ORANGE, bold=True)
add_bullets(s, 9.7, 4.5, 2.85, 1.15, [
    ("最小帧", "：心跳无体 25B，不是 26B"),
    ("角色", "：曾把 server/client 写反，按日志纠回"),
], size=9.8, after=4, spacing=1.02, bullet_color=ORANGE)
add_rect(s, 9.7, 5.82, 2.85, 0.67, fill=LIGHT2, line=None, radius=True)
add_text(s, 9.85, 5.91, 2.58, 0.48,
         "0x0200 体：28B 固定 + TLV\n0x01 里程 / 0xE1 温度", size=10, color=TEAL_DK,
         bold=True, spacing=1.08)
notes(s, "评审最容易盯住协议细节。这里只讲三处：帧结构、转义与校验、角色和消息编号。强调 0x8819 是特例，只回 0x0019，不能多回一个 0x0001。")

# ---------------------------------------------------------------- slide 6
s = new_slide()
add_header(s, 6, "03 / 系统设计", "四层架构：业务代码不碰设备节点")
add_picture_fit(s, ASSETS / "architecture.png", 0.4, 1.35, 8.95, 5.55)
add_card(s, 9.55, 1.38, 3.2, 5.3)
add_text(s, 9.78, 1.55, 2.75, 0.3, "分层与线程", size=16, color=TEAL_DK, bold=True)
layers = [
    ("业务层", "终端 / 平台 / 控制台"),
    ("服务层", "协议 / 状态 / GPS / TCP"),
    ("系统层", "线程 / 锁 / 时间 / socket"),
    ("硬件层", "HAL 模拟 / FS6818"),
]
y = 2.0
for i, (name, desc) in enumerate(layers):
    add_pill(s, 9.76, y, 0.78, name, [BLUE, TEAL, ORANGE, RGBColor(0x5B, 0x6B, 0x7C)][i],
             size=9.5)
    add_text(s, 10.65, y + 0.03, 1.85, 0.28, desc, size=10.5, color=INK)
    y += 0.72
add_rect(s, 9.75, 5.08, 2.8, 0.95, fill=LIGHT2, line=None, radius=True)
add_text(s, 9.92, 5.18, 2.48, 0.74,
         "5 个业务子线程\n+ 1 个控制台主线程\n状态用互斥锁保护", size=10.5,
         color=TEAL_DK, bold=True, spacing=1.08)
add_text(s, 9.78, 6.22, 2.75, 0.28, "HAL 两种后端，同一套业务", size=9.5, color=MUTED)
notes(s, "架构图不用逐字念。讲清楚：业务层通过状态快照拿数据，HAL 把文件、串口、ioctl 和内存模拟统一成接口；所以同一套业务代码可以在 Windows 模拟和 Linux 板级之间切换。")

# ---------------------------------------------------------------- slide 7
s = new_slide()
add_header(s, 7, "03 / 线程模型", "线程模型：状态是唯一汇聚点")
rows = [
    ["线程", "周期 / 触发", "职责"],
    ["控制台主线程", "阻塞 read(stdin)", "解析 help / info / uppath / sim / quit"],
    ["传感器线程", "200 ms", "读温度、箱门、网络，更新 state"],
    ["GPS 线程", "200 ms", "轮询定位、UTC、卫星数与里程"],
    ["显示线程", "20 ms", "按键 4/6 翻页；10 秒无键自动轮播"],
    ["LED 线程", "10 ms 分段", "启动 / 报警 / 故障 / 正常四类图形"],
    ["网络线程", "200 ms 重连", "收帧、心跳、位置、应答与重连"],
]
add_table(s, 0.55, 1.42, 8.55, 4.9, rows, col_widths=[1.35, 1.55, 5.2],
          font_size=11.2, header_size=11.2, row_height=[0.46, 0.64, 0.64, 0.64, 0.64, 0.64, 0.64])
add_card(s, 9.35, 1.42, 3.4, 4.9)
add_text(s, 9.6, 1.6, 2.95, 0.3, "共享状态约束", size=16, color=TEAL_DK, bold=True)
add_bullets(s, 9.58, 2.05, 2.95, 3.7, [
    ("快照", "：各线程只读自己需要的字段"),
    ("锁范围", "：只保护状态复制与更新"),
    ("不持锁", "做网络、串口或 STDIO"),
    ("退出", "：标志位 + 收尾 join"),
], size=11.4, after=8, spacing=1.08)
add_rect(s, 9.58, 4.65, 2.95, 1.28, fill=LIGHT2, line=None, radius=True)
add_text(s, 9.75, 4.76, 2.6, 0.25, "state.c 统一维护", size=10.8, color=TEAL_DK, bold=True)
add_text(s, 9.75, 5.08, 2.65, 0.7,
         "温度 · 箱门 · 风扇 · GPS\n报警位 · 状态位 · 阈值", size=9.8, color=INK, spacing=1.14)
add_rect(s, 0.55, 6.5, 12.2, 0.42, fill=LIGHT2, line=None, radius=True)
add_text(s, 0.78, 6.58, 11.9, 0.24,
         "采集、显示、报警、网络不直接互调，全部通过状态对象汇聚；这使线程之间可以独立验证。",
         size=11, color=TEAL_DK, bold=True)
notes(s, "线程表是用来证明‘所有功能都跑在子线程，主线程处理命令’的。补充互斥锁边界：拍照取快照，I/O 和打印不在持锁期间做。")

# ---------------------------------------------------------------- slide 8
s = new_slide()
add_header(s, 8, "04 / 关键实现", "关键实现：协议、状态、联动")
cards = [
    ("协议层", TEAL, [
        "7E / 7D 转义 + BCC",
        "22B header + body",
        "0x0200：28B + TLV",
        "0x8819 → 仅回 0x0019",
        "0x0001 ACK · 5B",
        "0x8001 平台应答",
    ]),
    ("状态机", ORANGE, [
        "temp > max → fan + buzzer",
        "temp < min → buzzer only",
        "door_alarm = request && door_open",
        "fatigue ≠ 0 → buzzer",
        "fan = auto || manual",
        "alarm/status 统一 recompute",
    ]),
    ("并发与 I/O", BLUE, [
        "sensor 200 ms",
        "LED 10 ms / display 20 ms",
        "主线程只读命令",
        "网络重连 200 ms",
        "状态锁保护复制 / 更新",
        "退出 join 已启动线程",
    ]),
]
for i, (title, accent, lines) in enumerate(cards):
    x = 0.55 + i * 4.12
    add_card(s, x, 1.4, 3.9, 4.35)
    add_rect(s, x, 1.4, 3.9, 0.08, fill=accent)
    add_text(s, x + 0.25, 1.65, 3.3, 0.32, title, size=17, color=INK, bold=True)
    yy = 2.2
    for line in lines:
        add_text(s, x + 0.25, yy, 3.38, 0.28, line, size=11.2, color=INK, font=MONO)
        yy += 0.55
add_rect(s, 0.55, 6.03, 12.2, 0.72, fill=LIGHT2, line=None, radius=True)
add_text(s, 0.78, 6.14, 11.8, 0.5,
         "报警位：bit2 疲劳/超时 · bit4 GNSS 故障 · bit15 蜂鸣器    |    状态位：bit1 定位 · bit22 箱门 · bit23 风扇 · bit24 继电器",
         size=10.8, color=TEAL_DK, bold=True)
notes(s, "用三张卡说明实现：协议层负责字节，状态机负责规则，线程负责节奏。可以把‘低温只报警不启动风扇’作为设计取舍的例子：课程要求联动风扇，但没有要求低温制冷，因此只告警。")

# ---------------------------------------------------------------- slide 9
s = new_slide()
add_header(s, 9, "04 / GPS 与轨迹", "GPS 与轨迹：从 NMEA 到 0x0200")
steps = [
    ("01", "读 NMEA", "GGA + RMC\n串口 115200 8N1", TEAL),
    ("02", "校验与换算", "校验和 / 度分 → 十进制\nUTC / 卫星数 / 高程", ORANGE),
    ("03", "形成轨迹", "400 ms 去重\n球面近似距离累计", BLUE),
]
for i, (num, title, desc, accent) in enumerate(steps):
    x = 0.6 + i * 4.1
    add_card(s, x, 1.42, 3.8, 1.72)
    add_circle(s, x + 0.25, 1.67, 0.5, accent, num, size=10.5)
    add_text(s, x + 0.93, 1.63, 2.65, 0.32, title, size=16, color=INK, bold=True)
    add_text(s, x + 0.93, 2.06, 2.6, 0.7, desc, size=10.8, color=MUTED, spacing=1.1)
add_card(s, 0.6, 3.45, 12.0, 2.4)
add_text(s, 0.88, 3.64, 5.6, 0.32, "uppath：历史轨迹逐点上报", size=17, color=TEAL_DK, bold=True)
add_text(s, 0.88, 4.08, 5.6, 1.4,
         "读取数据文件中的日期、时间、经纬度、高程、速度、航向、卫星数和里程；\n"
         "每点按 0x0200 发送，平台按 seq / 手机号 / 终端 ID 归入轨迹；\n"
         "模拟 / 串口两个后端共用 gps_data_t，发送时再组装位置体。",
         size=11.6, color=INK, spacing=1.2)
# right metric
add_text(s, 7.05, 3.66, 1.5, 0.65, "62", size=40, color=ORANGE, bold=True)
add_text(s, 8.15, 3.78, 4.0, 0.28, "课程轨迹点", size=12, color=MUTED)
add_text(s, 7.05, 4.42, 5.15, 0.27, "博物馆 → 中国地质大学（武汉）", size=11.5, color=INK, bold=True)
add_text(s, 7.05, 4.83, 5.15, 0.7,
         "位置周期 3 s · 心跳 10 s\nGPS 丢失 → bit4 + 故障灯；恢复后自动回到正常",
         size=11, color=MUTED, spacing=1.13)
add_text(s, 0.62, 6.28, 11.9, 0.26,
         "实现边界：只解析 GGA / RMC，不做多模、差分或全 NMEA 语句集；这是本课题的裁剪范围。",
         size=10.5, color=SOFT)
notes(s, "GPS 部分讲‘解析—换算—归集’三个动作。强调 62 点历史轨迹不是硬编码发几条假消息，而是从课程数据文件读取，按协议逐点发送；同样注明只实现了 GGA/RMC。")

# ---------------------------------------------------------------- slide 10
s = new_slide()
add_header(s, 10, "04 / 板级适配", "FS6818 板级适配：先核对节点，再谈上板")
rows = [
    ["对象", "设备 / 路径", "处理"],
    ["温度", "/dev/dht11 或 i2c-2 0x4F (LM75)", "DHT11 读 4B；LM75 I2C_RDWR 读 2B / 0.5℃"],
    ["箱门", "/dev/light_E", "read 1B；遮光 0/1，可由 GEO_DOOR_INVERT 反转"],
    ["风扇", "/dev/dc_motor、/dev/relay 或 GPIO", "ioctl DC_MOTOR / RELAY；否则 sysfs GPIO"],
    ["蜂鸣器", "/dev/beep 或 /sys/.../pwm.2", "ioctl BEEP_ON/OFF；否则写 PWM 周期/占空比"],
    ["显示 / 键盘", "/dev/zlg72xx (M4) 或 /dev/zlg7290", "ioctl SET_VAL 写 8B；GET_KEY 读键"],
    ["RGB LED", "/sys/class/leds/led1..3", "B 板高有效；M4 低有效，自动判定"],
]
add_table(s, 0.55, 1.42, 12.2, 4.15, rows, col_widths=[1.2, 4.5, 6.5],
          font_size=10.8, header_size=11, row_height=[0.44, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6])
# warning strip
add_rect(s, 0.55, 5.92, 12.2, 0.82, fill=PALE_ORANGE, line=None, radius=True)
add_text(s, 0.8, 6.02, 11.7, 0.3,
         "边界声明：当前模拟环境没有 FS6818 实验板，已完成代码与驱动接口核对，尚未上板验收。",
         size=12.5, color=RGBColor(0x9A, 0x5D, 0x07), bold=True)
add_text(s, 0.8, 6.36, 11.7, 0.26,
         "GEO_LINUX_STRICT=1 可在缺少必需节点时让初始化直接失败；默认记录告警并把该状态标记为无效。",
         size=10.2, color=RGBColor(0x7A, 0x55, 0x1B))
notes(s, "这一页务必主动说边界，不要等评委问。驱动节点和极性是从课程 rootfs / 驱动样例与源码核对的；没在真实 FS6818 上跑过。把‘缺温度节点不会当成 0℃’作为健壮性设计点。")

# ---------------------------------------------------------------- slide 11
s = new_slide()
add_header(s, 11, "04 / 平台联动", "平台联动：长时间开门告警的闭环")
add_text(s, 0.6, 1.35, 12.0, 0.28,
         "终端执行，平台判定；触发依据是 0x0200 的状态位，而不是本地说一句‘超时了’。",
         size=12, color=MUTED)
steps = [
    ("01", "终端上报", "0x0200\n状态位 bit22 = 1\n箱门打开", TEAL),
    ("02", "平台计时", "按位置回调累计开启时间\n超过 --door-timeout", ORANGE),
    ("03", "平台下发", "0x8811(1)\n终端置报警位 bit15\n蜂鸣器响，回 0x0001", RED),
    ("04", "关门解除", "平台下发 0x8811(0)\n终端清请求与报警\n蜂鸣器停止", BLUE),
]
for i, (num, title, desc, accent) in enumerate(steps):
    x = 0.55 + i * 3.12
    add_card(s, x, 1.85, 2.86, 3.25)
    add_circle(s, x + 0.22, 2.07, 0.55, accent, num, size=11)
    add_text(s, x + 0.22, 2.78, 2.4, 0.34, title, size=16, color=INK, bold=True)
    add_text(s, x + 0.22, 3.22, 2.46, 1.6, desc, size=10.8, color=MUTED, spacing=1.12)
    tag_fill = LIGHT2 if i == 0 else PALE_ORANGE if i == 1 else PALE_RED if i == 2 else PALE_BLUE
    tag_color = TEAL_DK if i == 0 else RGBColor(0x9A, 0x5D, 0x07) if i == 1 else RED if i == 2 else BLUE
    add_pill(s, x + 0.22, 4.36, 2.35,
             ["bit22 = 1", "> 10s", "bit15 = 1", "bit15 = 0"][i],
             tag_fill, color=tag_color, size=9.5)
    if i < 3:
        add_shape = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.94), Inches(3.22),
                                       Inches(0.18), Inches(0.3))
        add_shape.shadow.inherit = False
        add_shape.fill.solid()
        add_shape.fill.fore_color.rgb = SOFT
        add_shape.line.fill.background()
add_rect(s, 0.55, 5.48, 12.2, 0.95, fill=LIGHT2, line=None, radius=True)
add_text(s, 0.8, 5.6, 11.75, 0.32,
         "终端收到 0x8811(1) 后才置‘报警请求’；只有门仍开才生效，关门即清除请求。",
         size=11.5, color=TEAL_DK, bold=True)
add_text(s, 0.8, 5.96, 11.75, 0.32,
         "测试用例把门超时缩短到 2 秒；现场默认 10 秒，可通过 --door-timeout 调整。平台角色同时记录完整状态。",
         size=10.5, color=MUTED)
notes(s, "强调分布式职责：平台拥有计时和判定，终端只执行报警并在 0x0001 里确认。这样即使本地门状态抖动，平台仍能基于上报状态做一致判断；门关后必须解除，避免一直响。")

# ---------------------------------------------------------------- slide 12
s = new_slide()
add_header(s, 12, "05 / 测试", "测试设计：协议单元 + 端到端联调")
tests = [
    ("01", "协议单元测试", "tests/test_protocol.py", [
        "独立 Python 实现 7E / BCC / BCD",
        "校验 0x0200 体、UTC、TLV 0x01 / 0xE1",
        "0x8811 → 0x0001 逐字节比对",
        "0x8001 下行帧构造",
        "帧长 / 流水号 / BCD 时间断言",
    ], TEAL),
    ("02", "端到端联调", "tests/test_sim_discovery.py", [
        "真实 TCP：终端 client ↔ 平台 server",
        "阈值、温度、箱门、风扇、电话、疲劳",
        "62 点 uppath、按键、10 秒循环、GPS 故障",
        "0x8001 应答位置 / 心跳",
        "日志写入 results/ 供复核",
    ], BLUE),
]
for i, (num, title, path, items, accent) in enumerate(tests):
    x = 0.6 + i * 6.25
    add_card(s, x, 1.42, 5.95, 3.3)
    add_circle(s, x + 0.25, 1.63, 0.5, accent, num, size=10.5)
    add_text(s, x + 0.92, 1.54, 2.0, 0.32, title, size=17, color=INK, bold=True)
    add_text(s, x + 0.92, 1.95, 4.55, 0.26, path, size=10.5, color=TEAL_DK, font=MONO)
    add_bullets(s, x + 0.28, 2.48, 5.28, 1.9, items, size=11.8, after=6, spacing=1.07,
                bullet_color=accent)
# command strip
add_rect(s, 0.6, 5.02, 12.0, 1.08, fill=NAVY, line=None, radius=True)
add_text(s, 0.85, 5.17, 11.5, 0.26, "复现", size=10, color=ORANGE, bold=True)
add_text(s, 0.85, 5.48, 11.3, 0.3,
         "scripts\\build_windows.bat          python tests\\run_tests.py",
         size=11.2, color=WHITE, font=MONO)
add_text(s, 0.62, 6.38, 12.0, 0.5,
         "断言不只看‘能否连通’：同时核对方向、消息 ID、seq、状态位、温度/门/风扇联动和日志落盘。",
         size=11.5, color=MUTED)
notes(s, "测试分两层：协议单元测试用独立 Python 实现交叉验证 C 端编码，避免‘自己写自己验’；端到端测试用两个真实进程走 TCP。最后一句是最重要的测试原则：不能只测有没有连上。")

# ---------------------------------------------------------------- slide 13
s = new_slide()
add_header(s, 13, "05 / 运行结果", "运行结果：可重复的模拟验收")
add_picture_fit(s, ASSETS / "console_evidence.png", 0.45, 1.4, 9.55, 5.55)
# right metrics
metrics = [
    ("2 / 2", "测试套件 PASS", TEAL_DK),
    ("62", "历史轨迹点", ORANGE),
    ("402 / 529", "终端 / 平台日志行", BLUE),
    ("0", "returncode", RGBColor(0x0F, 0x7F, 0x73)),
]
yy = 1.48
for i, (num, label, color) in enumerate(metrics):
    add_card(s, 10.15, yy, 2.75, 0.98)
    add_text(s, 10.33, yy + 0.12, 2.4, 0.35, num, size=22, color=color, bold=True)
    add_text(s, 10.33, yy + 0.55, 2.4, 0.24, label, size=10, color=MUTED)
    yy += 1.08
add_rect(s, 10.15, 5.86, 2.75, 0.58, fill=PALE_ORANGE, line=None, radius=True)
add_text(s, 10.28, 5.94, 2.5, 0.4, "模拟 HAL\n不等同于上板实测", size=9.8,
         color=RGBColor(0x9A, 0x5D, 0x07), bold=True, spacing=1.05)
notes(s, "这一页只用真实执行结果：两项测试 PASS、62 点历史轨迹、日志文件行数和返回码。再次明确这是模拟 HAL 的验收，不是上板测试。")

# ---------------------------------------------------------------- slide 14
s = new_slide()
add_header(s, 14, "06 / 边界", "边界与改进：把未做的说清楚")
limits = [
    ("未上板", "没有 FS6818 实板，驱动加载、时序、EC20 拨号与 GNSS 待现场验证。", PALE_ORANGE, ORANGE),
    ("显示精度", "七段数码管无小数点，M4 无负号；显示取整，负值用 A 标记，不替代协议精度。", PALE_RED, RED),
    ("GPS 范围", "串口后端只解析 GGA / RMC，未实现多模、差分或完整 NMEA 语句集。", PALE_BLUE, BLUE),
    ("协议裁剪", "按课程 V2.1 裁剪版实现，未做分包、加密和注册鉴权。", PALE_PURPLE, PURPLE),
]
for i, (title, body, fill, accent) in enumerate(limits):
    col = i % 2
    row = i // 2
    x = 0.6 + col * 6.15
    y = 1.48 + row * 1.83
    add_card(s, x, y, 5.85, 1.55, fill=fill, line=None)
    add_rect(s, x, y, 0.08, 1.55, fill=accent)
    add_text(s, x + 0.28, y + 0.18, 5.1, 0.32, title, size=16, color=INK, bold=True)
    add_text(s, x + 0.28, y + 0.57, 5.25, 0.82, body, size=11, color=RGBColor(0x46, 0x55, 0x62),
             spacing=1.1)
add_text(s, 0.6, 5.25, 4.0, 0.24, "下一步优先级", size=11, color=MUTED, bold=True)
next_steps = ["真机驱动与极性验证", "EC20 拨号 / GNSS", "交叉编译回归", "事件驱动降低轮询"]
for i, step in enumerate(next_steps):
    x = 0.6 + i * 3.08
    add_pill(s, x, 5.58, 2.8, step, WHITE, color=INK, size=10.5)
add_text(s, 0.62, 6.28, 11.8, 0.5,
         "这些不是‘缺陷隐藏’，而是已知边界。先能让模拟链路可重复，再进入真实硬件，修改时才有对照基线。",
         size=11.5, color=TEAL_DK, bold=True)
notes(s, "主动讲限制：真实板卡、数码管精度、GPS 语句范围、协议裁剪范围。后面给出下一步优先级。这里要建立可信度，不要把未做的说成已完成。")

# ---------------------------------------------------------------- slide 15
s = dark_slide()
add_circle(s, 10.55, -1.6, 4.2, RGBColor(0x12, 0x31, 0x50))
add_text(s, 0.75, 0.62, 7.6, 0.3, "06 / 总结", size=10.5, color=ORANGE, bold=True)
add_text(s, 0.75, 1.02, 8.5, 0.8, "把一条监控闭环跑通", size=38, color=WHITE, bold=True)
add_text(s, 0.78, 1.86, 6.8, 0.32, "成果不是一页框图，而是可执行、可复现、可追问的证据链。",
         size=13.5, color=RGBColor(0xB9, 0xD9, 0xD4))
summaries = [
    ("业务闭环", "温度 / 箱门 / 位置 → 状态位与报警位 → 0x0200 → 平台"),
    ("可验证", "协议单测 + 真实 TCP 联调 + 日志与证据文件"),
    ("可移植", "HAL 隔离模拟硬件与 FS6818，业务代码共用"),
]
yy = 2.5
for i, (title, body) in enumerate(summaries):
    add_text(s, 0.78, yy, 0.42, 0.3, f"0{i+1}", size=12, color=ORANGE, bold=True)
    add_text(s, 1.28, yy - 0.04, 5.9, 0.3, title, size=15.5, color=WHITE, bold=True)
    add_text(s, 1.28, yy + 0.28, 6.2, 0.5, body, size=11.5, color=RGBColor(0xC9, 0xDC, 0xE7),
             spacing=1.08)
    yy += 0.95
# right thanks
add_text(s, 8.55, 2.38, 4.0, 1.3, "谢谢", size=60, color=WHITE, bold=True)
add_text(s, 8.62, 3.48, 4.0, 0.4, "请各位老师批评指正", size=15, color=RGBColor(0xB9, 0xD9, 0xD4))
add_line(s, 8.62, 4.1, 12.35, 4.1, color=RGBColor(0x2B, 0x4E, 0x69), width=1.0)
add_text(s, 8.62, 4.25, 3.8, 0.28, "代码与证据", size=10, color=ORANGE, bold=True)
add_text(s, 8.62, 4.57, 4.0, 0.28, "github.com/750279141-code/keshe", size=11.3, color=WHITE, font=MONO)
add_text(s, 8.62, 5.2, 4.0, 0.24, "AI 使用边界", size=10, color=ORANGE, bold=True)
add_text(s, 8.62, 5.52, 3.95, 0.8,
         "辅助代码审查、测试构思与文档排版；\n所有测试结论由实际日志与源码核验。",
         size=10.2, color=RGBColor(0xC9, 0xDC, 0xE7), spacing=1.08)
add_text(s, 0.78, 6.4, 8.0, 0.3,
         "汇报人：陈XX    ·    2026.12.25    ·    课题二：地质样品运输监控终端",
         size=10, color=RGBColor(0x8F, 0xAD, 0xC1))
notes(s, "收尾只留三个关键词：闭环、可验证、可移植。最后在时间允许时展示 GitHub、说明 AI 使用边界。不要回避未上板的事实，把它作为下一步工作。")

prs.save(OUT)
print(f"generated: {OUT}")
print(f"slides: {len(prs.slides)}")
