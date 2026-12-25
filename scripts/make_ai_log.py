# -*- coding: utf-8 -*-
"""Generate the AI usage record for the geo-terminal project.

Run with the bundled Python (python-docx 1.2.0):
    python scripts/make_ai_log.py
"""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "AI使用记录_课题二.docx"

NAVY = RGBColor(0x17, 0x32, 0x4D)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
ORANGE = RGBColor(0xB4, 0x53, 0x09)
GREY = RGBColor(0x55, 0x63, 0x70)
BODY = RGBColor(0x22, 0x2B, 0x33)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = "EAF2F5"
LIGHT2 = "F6F9FB"
WARN = "FFF4DD"


def set_run_font(run, name="宋体", size=10.5, bold=False, color=None, italic=False):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color


def add_par(doc, text="", style=None, size=10.5, bold=False, color=BODY,
            font="宋体", align=None, before=0, after=4, line=1.35, indent=True):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Cm(0.74)
    if align is not None:
        p.alignment = align
    if text:
        r = p.add_run(text)
        set_run_font(r, font, size, bold, color)
    return p


def add_heading(doc, text, before=12, after=6):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "微软雅黑", 14, True, NAVY)
    # bottom accent rule
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "0F766E")
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def set_cell_margins(table, top=70, bottom=70, left=100, right=100):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for key, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{key}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def set_col_widths(table, widths):
    table.autofit = False
    grid = table._tbl.tblGrid
    for i, col in enumerate(grid.gridCol_lst):
        col.set(qn("w:w"), str(int(widths[i] * 567)))
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            cell.width = Cm(widths[i])


def add_table_borders(table, color="9CB6C4", sz="6"):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def fill_cell(cell, text, size=9.0, bold=False, color=BODY, align=None,
              bg=None, font="宋体"):
    # Clear any default/left-over paragraph, then write one clean paragraph.
    p = cell.paragraphs[0]
    for ch in list(p._p):
        pass
    p.clear()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.15
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    set_run_font(r, font, size, bold, color)
    if bg:
        shade(cell, bg)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def make_table(doc, headers, rows, widths, header_fill="17324D", zebra=True,
               first_col_bold=True):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    add_table_borders(table)
    set_col_widths(table, widths)
    set_cell_margins(table)
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        fill_cell(hdr.cells[i], h, size=9.0, bold=True, color=WHITE,
                  align=WD_ALIGN_PARAGRAPH.CENTER, bg=header_fill)
        for par in hdr.cells[i].paragraphs:
            par.paragraph_format.keep_with_next = True
    set_repeat_header(hdr)
    for ridx, row in enumerate(rows):
        cells = table.add_row().cells
        bg = LIGHT2 if (zebra and ridx % 2 == 1) else "FFFFFF"
        for cidx, val in enumerate(row):
            fill_cell(cells[cidx], val, size=8.8, bold=(first_col_bold and cidx == 0),
                      align=WD_ALIGN_PARAGRAPH.CENTER if cidx == 0 else WD_ALIGN_PARAGRAPH.LEFT,
                      bg=bg)
    return table


def set_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def add_page_field(par):
    r = par.add_run("第 ")
    set_run_font(r, "宋体", 8.5, color=GREY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r2 = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    r2.append(t)
    fld.append(r2)
    par._p.append(fld)
    r3 = par.add_run(" 页 / 共 ")
    set_run_font(r3, "宋体", 8.5, color=GREY)
    fld2 = OxmlElement("w:fldSimple")
    fld2.set(qn("w:instr"), "NUMPAGES")
    r4 = OxmlElement("w:r")
    t2 = OxmlElement("w:t")
    t2.text = "4"
    r4.append(t2)
    fld2.append(r4)
    par._p.append(fld2)
    r5 = par.add_run(" 页")
    set_run_font(r5, "宋体", 8.5, color=GREY)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.25)
    sec.bottom_margin = Cm(2.15)
    sec.left_margin = Cm(2.35)
    sec.right_margin = Cm(2.15)

    # Normal style
    normal = doc.styles["Normal"]
    normal.font.name = "宋体"
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.line_spacing = 1.35
    normal.paragraph_format.space_after = Pt(4)

    # Header
    hdr = sec.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hdr.add_run("AI 使用记录  ·  地质样品运输监控终端（课题二）")
    set_run_font(r, "微软雅黑", 8.5, color=GREY)
    pPr = hdr._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), "A8BBC7")
    pBdr.append(bottom)
    pPr.append(pBdr)

    # Footer
    ftr = sec.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_page_field(ftr)

    # Title block
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("AI 使用记录")
    set_run_font(r, "微软雅黑", 26, True, NAVY)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run("地质样品运输监控终端（课题二）  ·  2026/2027-1学期嵌入式方向生产实习")
    set_run_font(r, "微软雅黑", 10, False, TEAL)

    # Info table
    info = doc.add_table(rows=5, cols=4)
    info.alignment = WD_TABLE_ALIGNMENT.CENTER
    info.style = "Table Grid"
    add_table_borders(info)
    set_col_widths(info, [2.2, 5.9, 2.1, 5.8])
    set_cell_margins(info, top=75, bottom=75)
    rows = [
        ("姓名", "陈XX", "学号", "________"),
        ("班级", "________", "指导教师", "________"),
        ("课程", "2026/2027-1学期 23 级计科（校企）嵌入式方向生产实习", "", ""),
        ("课题", "课题二：地质样品运输监控终端", "", ""),
        ("记录日期", "2026 年 12 月 25 日", "", ""),
    ]
    for ridx, row in enumerate(rows):
        if ridx >= 2:
            info.cell(ridx, 1).merge(info.cell(ridx, 3))
        fill_cell(info.cell(ridx, 0), row[0], bold=True, bg=LIGHT)
        fill_cell(info.cell(ridx, 1), row[1], bg="FFFFFF")
        if ridx < 2:
            fill_cell(info.cell(ridx, 2), row[2], bold=True, bg=LIGHT)
            fill_cell(info.cell(ridx, 3), row[3], bg="FFFFFF")

    add_heading(doc, "一、使用范围与原则", before=10)
    add_par(doc,
            "本记录说明在完成课题二代码、测试与验收材料时使用 AI 编程助手的范围、方式和核对过程。"
            "使用的工具为 DeepSeek Harness 中的 DeepSeek 编程助手，交互方式为多轮自然语言对话、"
            "读取/修改代码与文档、执行命令、比对日志和逐页检查渲染结果。")
    add_par(doc,
            "AI 参与需求梳理、C 代码初稿、Python 自动化测试、图表、Word 报告、实习日志和答辩 PPT 的生成与排版；"
            "提交前通过本地编译、自动化测试、协议示例逐字节比对、日志核对和文档渲染检查进行验证。"
            "所有结论以实际代码、测试输出与日志为依据，不以 AI 的自述作为验收依据。")
    add_par(doc,
            "本记录按任务阶段汇总，不对应每天独立的 AI 会话；项目实习时间线为 2026-12-14 至 2026-12-25，"
            "记录日期为材料整理日期。AI 未替代真实 FS6818 上板实验；由于环境没有实验板，"
            "板级部分只完成设备节点、示例驱动接口和极性规则的代码核对。")

    p = add_par(doc, "使用边界", bold=True, color=ORANGE, indent=False, before=4, after=2)
    add_par(doc,
            "真实板卡上的驱动加载、传感器时序、EC20 拨号和 GNSS 现场验证尚未执行；"
            "学生姓名、学号、班级和指导教师仍为占位，提交前必须替换。"
            "AI 输出的代码和文字均需由学生本人理解、复核并承担提交责任。", indent=False, after=6)

    doc.add_page_break()

    add_heading(doc, "二、使用过程记录", before=0)
    headers = ["阶段", "任务与目标", "AI 主要输出", "核对方式"]
    data = [
        ("需求与协议",
         "读课题二任务书、协议 V2.1 和数据指令，整理消息清单与字段表。",
         "逐字段梳理 0x0200/0x0001/0x0002/0x0019/0x8001/0x8811~0x8819 的方向、长度和应答；"
         "核对示例帧。",
         "人工对照课程任务书与协议原文；逐字节比对示例帧；确认 bit 位定义。"),
        ("代码与架构",
         "建立可编译的 C 工程，支持终端/平台双角色、模拟与板级 HAL、多线程和命令行。",
         "生成 protocol/state/net/gps/hal/os/app 等模块，给出 Makefile 与 Windows 构建脚本。",
         "MSVC 编译；检查线程退出、互斥锁范围与 HAL 接口；不把板级代码等同于上板实测。"),
        ("业务与联动",
         "实现温湿度/箱门采集、风扇和蜂鸣器联动、数码管显示、按键翻页、LED 四类图形与轨迹上传。",
         "实现 10 页显示、4/6 翻页、10 秒自动轮播、温度/门/疲劳报警、62 点 uppath 和 NMEA 解析。",
         "本地 TCP 双进程联调；日志核对温度、箱门、风扇、蜂鸣器、按键和 GPS 故障；查看渲染页面。"),
        ("板级适配",
         "按 FS6818B/M4 的示例驱动适配 ZLG7290/72xx、LM75/DHT11、光电开关、蜂鸣器、电机和 RGB LED。",
         "编写 hal_linux.c：自动探测设备节点，支持 GEO_* 覆盖、极性配置和严格模式。",
         "对照 rootfs 样例与驱动源码核对接入方式和 ioctl；明确尚未上板。"),
        ("测试与证据",
         "让验收可重复：协议单测 + 真实 TCP 端到端场景，并保存日志。",
         "两套 Python 测试覆盖 0x0200/TLV、0x8811、阈值、温度、箱门、控制命令、62 点轨迹、"
         "按键/超时与 GPS 故障。",
         "本机实际运行；核对 PASS/returncode=0、日志方向与消息 ID；记录行数以最终日志为准。"),
        ("文档与答辩",
         "生成源码说明、实习日志、学生实习报告、答辩 PPT 和 AI 使用记录。",
         "生成 README、架构/协议/部署图、报告、5 页日志、15 页 PPT 与本记录。",
         "Word/PowerPoint 打开与重新导出；检查目录、页码、表格、图片和占位符；逐页查看渲染结果。"),
        ("交付检查",
         "整理 GitHub 仓库和最终交付包。",
         "初始化版本库、整理 docs/results、核对链接和交付清单。",
         "查看 git 状态/提交；复核文件名、路径、链接与证据；提醒替换个人信息。"),
    ]
    table = make_table(doc, headers, data, [2.3, 4.2, 5.5, 3.9])
    # Keep table row content from splitting when possible.
    for row in table.rows[1:]:
        for cell in row.cells:
            for par in cell.paragraphs:
                par.paragraph_format.keep_with_next = True

    add_heading(doc, "三、关键提示词与 AI 输出")
    p = add_par(doc,
                "以下为按会话要点整理的提示摘要，不是逐字转录；为便于课程检查，保留任务意图和核对要求。",
                size=9.5, color=GREY, indent=False, after=5)
    prompts = [
        ("任务总提示",
         "按课程要求完成课题二，生成完整代码、运行结果，并交付项目源码、实习日志、学生实习报告、"
         "答辩 PPT、AI 使用记录和 GitHub 链接。"),
        ("实现与验证提示",
         "按协议 V2.1 实现 0x0200 位置上报、0x8811 等控制命令和终端/平台应答，给出可重复的自动化测试；"
         "结果必须与日志一致。"),
        ("核对与边界提示",
         "逐项核对报告、日志、PPT 与源码协议，区分模拟验收和真实上板；保留学生信息占位并说明限制。"),
    ]
    for title, text in prompts:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(title)
        set_run_font(r, "微软雅黑", 10.5, True, TEAL)
        # light quote block
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        left = OxmlElement("w:left")
        left.set(qn("w:val"), "single")
        left.set(qn("w:sz"), "18")
        left.set(qn("w:space"), "8")
        left.set(qn("w:color"), "0F766E")
        pBdr.append(left)
        pPr.append(pBdr)
        p.paragraph_format.left_indent = Cm(0.35)
        p2 = add_par(doc, text, size=9.8, indent=False, after=5)
        p2.paragraph_format.left_indent = Cm(0.35)

    add_heading(doc, "四、AI 输出中发现并修正的问题")
    fix_headers = ["问题", "AI 初始输出/风险", "修正依据与处理"]
    fixes = [
        ("协议消息体属性",
         "一度把 bit10 当作 BCD 转义标志。",
         "回查协议 V2.1 原文：bit10~12 为加密标识、bit13 为分包标识、bit14~15 保留；"
         "修正协议图、报告和 README，7E/7D 转义始终按帧规则执行。"),
        ("TCP 角色",
         "初版默认与测试启动顺序把平台/终端角色写反。",
         "按协议改为平台 TCP server、终端 TCP client；调整测试启动顺序与断言方向，重跑通过。"),
        ("心跳最小帧长",
         "最小帧常量设为 26，导致无消息体的 25 字节心跳被丢弃。",
         "按 22B 头 + 0B 体 + 1B 校验 + 2B 标志改为 25，并加入端到端心跳覆盖。"),
        ("显示与 LED 极性",
         "未考虑 7 段数码管无小数点、M4 无负号以及板型极性差异。",
         "改为整数显示、M4 负号 A、B 高有效/M4 低有效自动判定，并在文档中注明精度边界。"),
        ("日志数字同步",
         "报告曾记录 404/534 行，最后一次重跑为 402/529。",
         "以最终 results 日志为准，更新报告摘要、报告表格和 PPT 指标；说明行数随调度时序略有波动。"),
        ("真实硬件范围",
         "环境没有 FS6818 实验板，无法完成上板验证。",
         "在报告、PPT、README 和本记录中明确边界；不把模拟测试写成真实硬件结果。"),
    ]
    table2 = make_table(doc, fix_headers, fixes, [2.6, 5.2, 8.1])
    for row in table2.rows[1:]:
        for cell in row.cells:
            for par in cell.paragraphs:
                par.paragraph_format.keep_with_next = True

    add_heading(doc, "五、提交前核对清单")
    items = [
        "把封面、日志表头、PPT 和本记录中的姓名“陈XX”、学号、班级、指导教师替换为真实信息。",
        "在本机重新执行 scripts/build_windows.bat 和 tests/run_tests.py，确认两套测试均 PASS、returncode=0。",
        "打开报告、日志和 PPT，检查目录页码、表格、图片、中文显示和幻灯片页脚；确认没有文字溢出。",
        "确认 docs/ 中的文件与 GitHub 仓库同步，并保存项目的可复现运行日志。",
        "继续在真实 FS6818 上完成驱动加载、设备节点、EC20 拨号、GNSS 现场定位和极性验证。",
    ]
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.25
        r = p.add_run(item)
        set_run_font(r, "宋体", 10.2, color=BODY)

    p = add_par(doc,
                "声明：本记录如实说明 AI 在代码、测试和文档整理中的参与范围。AI 不替代学生本人的理解、"
                "实验操作和最终核对；本项目的板级代码仍需在真实 FS6818 实验平台上验证。",
                size=9.8, color=BODY, indent=False, before=8, after=10)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    for edge in ("top", "bottom", "left", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6")
        el.set(qn("w:space"), "6")
        el.set(qn("w:color"), "B6C4CD")
        pBdr.append(el)
    pPr.append(pBdr)
    shade_par = OxmlElement("w:shd")
    shade_par.set(qn("w:val"), "clear")
    shade_par.set(qn("w:color"), "auto")
    shade_par.set(qn("w:fill"), "F6F9FB")
    pPr.append(shade_par)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("学生签名：________________        日期：2026 年 12 月 25 日")
    set_run_font(r, "宋体", 10, color=BODY)

    # core properties
    props = doc.core_properties
    props.title = "AI 使用记录 地质样品运输监控终端 课题二"
    props.author = "陈XX"
    props.subject = "2026/2027-1学期生产实习"
    props.keywords = "AI使用记录,嵌入式,协议V2.1,FS6818"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"generated: {OUT}")


if __name__ == "__main__":
    build()
