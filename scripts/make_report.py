"""Build the student internship report (Word)."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ASSETS = DOCS / "assets"
OUT = DOCS / "学生实习报告_课题二.docx"

NAVY = RGBColor(0x17, 0x32, 0x4D)
GRAY = RGBColor(0x59, 0x6B, 0x7A)
DARK = RGBColor(0x21, 0x2A, 0x33)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def set_run_font(run, east="宋体", ascii_font="Times New Roman", size=12,
                 bold=None, color=None, italic=None):
    run.font.name = ascii_font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)
    rfonts.set(qn("w:eastAsia"), east)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def style_font(style, east="宋体", ascii_font="Times New Roman", size=12,
               bold=False, color=None):
    style.font.name = ascii_font
    style.font.size = Pt(size)
    style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)
    rfonts.set(qn("w:eastAsia"), east)


def shade_paragraph(p, color):
    ppr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    ppr.append(shd)


def add_bottom_border(p, color="B8C2CC"):
    ppr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    ppr.append(pbdr)


def add_page_field(paragraph, field, placeholder="1"):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {field} "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(text)
    run._r.append(end)


def cell_shading(cell, color):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    tcpr.append(shd)


def cell_margins(table, top=50, bottom=50, left=80, right=80):
    tblpr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblpr.append(mar)


def set_repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    trpr.append(el)


def set_cant_split(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trpr.append(el)


def set_table_borders(table, color="B8C2CC"):
    tblpr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblpr.append(borders)


class Report:
    def __init__(self):
        self.doc = Document()
        self._setup()

    def _setup(self):
        doc = self.doc
        sec = doc.sections[0]
        sec.page_width = Cm(21)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.5)
        sec.bottom_margin = Cm(2.3)
        sec.left_margin = Cm(3.0)
        sec.right_margin = Cm(2.5)
        sec.header_distance = Cm(1.4)
        sec.footer_distance = Cm(1.4)
        sec.different_first_page_header_footer = True

        normal = doc.styles["Normal"]
        style_font(normal, size=12)
        normal.paragraph_format.line_spacing = 1.5
        normal.paragraph_format.space_before = Pt(0)
        normal.paragraph_format.space_after = Pt(0)
        normal.paragraph_format.first_line_indent = Pt(24)
        normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        for name, size, before, after in (
            ("Heading 1", 18, 0, 18),
            ("Heading 2", 15, 12, 8),
            ("Heading 3", 13, 10, 6),
        ):
            st = doc.styles[name]
            st.font.name = "微软雅黑"
            rpr = st.element.get_or_add_rPr()
            rfonts = rpr.find(qn("w:rFonts"))
            if rfonts is None:
                rfonts = OxmlElement("w:rFonts")
                rpr.insert(0, rfonts)
            rfonts.set(qn("w:ascii"), "Microsoft YaHei")
            rfonts.set(qn("w:hAnsi"), "Microsoft YaHei")
            rfonts.set(qn("w:eastAsia"), "微软雅黑")
            st.font.size = Pt(size)
            st.font.bold = True
            st.font.color.rgb = NAVY
            st.paragraph_format.space_before = Pt(before)
            st.paragraph_format.space_after = Pt(after)
            st.paragraph_format.line_spacing = 1.15
            st.paragraph_format.first_line_indent = Pt(0)
            st.paragraph_format.keep_with_next = True
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        caption = doc.styles["Caption"]
        style_font(caption, size=9, color=GRAY)
        caption.font.bold = False
        caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption.paragraph_format.first_line_indent = Pt(0)
        caption.paragraph_format.space_before = Pt(3)
        caption.paragraph_format.space_after = Pt(8)
        caption.paragraph_format.line_spacing = 1.0
        caption.paragraph_format.keep_with_next = False

        from docx.enum.style import WD_STYLE_TYPE
        ref = doc.styles.add_style("Reference Item", WD_STYLE_TYPE.PARAGRAPH)
        style_font(ref, size=10.5)
        ref.paragraph_format.left_indent = Cm(0.74)
        ref.paragraph_format.first_line_indent = Cm(-0.74)
        ref.paragraph_format.line_spacing = 1.3
        ref.paragraph_format.space_after = Pt(4)
        ref.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        code = doc.styles.add_style("Code Block", WD_STYLE_TYPE.PARAGRAPH)
        style_font(code, east="宋体", ascii_font="Consolas", size=9)
        code.paragraph_format.left_indent = Cm(0.3)
        code.paragraph_format.right_indent = Cm(0.2)
        code.paragraph_format.first_line_indent = Pt(0)
        code.paragraph_format.line_spacing = 1.0
        code.paragraph_format.space_before = Pt(5)
        code.paragraph_format.space_after = Pt(7)
        code.paragraph_format.keep_together = True
        code.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        header = sec.header.paragraphs[0]
        header.alignment = WD_ALIGN_PARAGRAPH.CENTER
        header.paragraph_format.space_after = Pt(0)
        run = header.add_run("生产实习报告  ·  地质样品运输监控终端")
        set_run_font(run, east="微软雅黑", ascii_font="Microsoft YaHei", size=9, color=GRAY)
        add_bottom_border(header)

        footer = sec.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = footer.add_run("第 ")
        set_run_font(run, size=9, color=GRAY)
        add_page_field(footer, "PAGE")
        run = footer.add_run(" 页 / 共 ")
        set_run_font(run, size=9, color=GRAY)
        add_page_field(footer, "NUMPAGES")
        run = footer.add_run(" 页")
        set_run_font(run, size=9, color=GRAY)

        doc.core_properties.title = "生产实习报告：地质样品运输监控终端"
        doc.core_properties.subject = "2026/2027-1学期 23级计科（校企）嵌入式方向 课题二"
        doc.core_properties.author = "________"
        doc.core_properties.keywords = "嵌入式Linux, 地质样品运输, 协议V2.1, GPS, TCP, FS6818"

    # ---------- primitives ----------
    def p(self, text="", style=None, first_indent=True, align=None, bold=False, size=None,
          color=None, font=None, keep_with_next=False):
        para = self.doc.add_paragraph(style=style)
        if not first_indent:
            para.paragraph_format.first_line_indent = Pt(0)
        if align is not None:
            para.alignment = align
        para.paragraph_format.keep_with_next = keep_with_next
        if text:
            text = text.replace("`", "")
            run = para.add_run(text)
            set_run_font(run, east=font or "宋体",
                         ascii_font={"宋体": "Times New Roman", "微软雅黑": "Microsoft YaHei",
                                     "黑体": "SimHei"}.get(font or "宋体", "Times New Roman"),
                         size=size or 12, bold=bold, color=color)
        return para

    def h1(self, text, page_break=True):
        para = self.doc.add_heading(text, level=1)
        if page_break:
            para.paragraph_format.page_break_before = True
        return para

    def h2(self, text):
        return self.doc.add_heading(text, level=2)

    def h3(self, text):
        return self.doc.add_heading(text, level=3)

    def caption(self, text):
        para = self.doc.add_paragraph(style="Caption")
        para.add_run(text)
        return para

    def table(self, caption, headers, rows, widths, font_size=9.5):
        table = self.doc.add_table(rows=2, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        set_table_borders(table)
        cell_margins(table)
        for i, width in enumerate(widths):
            table.columns[i].width = Cm(width)

        # Caption is the first (merged) row so it always travels with the table.
        title_row = table.rows[0]
        set_cant_split(title_row)
        title_cell = title_row.cells[0].merge(title_row.cells[-1])
        cell_shading(title_cell, "EAF2F7")
        title_para = title_cell.paragraphs[0]
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_para.paragraph_format.first_line_indent = Pt(0)
        title_para.paragraph_format.line_spacing = 1.1
        title_para.paragraph_format.space_before = Pt(2)
        title_para.paragraph_format.space_after = Pt(2)
        run = title_para.add_run(caption)
        set_run_font(run, size=9, bold=True, color=NAVY)

        hdr = table.rows[1]
        set_repeat_header(hdr)
        for i, text in enumerate(headers):
            cell = hdr.cells[i]
            cell.width = Cm(widths[i])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cell_shading(cell, "17324D")
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.first_line_indent = Pt(0)
            para.paragraph_format.line_spacing = 1.1
            para.paragraph_format.space_before = Pt(1)
            para.paragraph_format.space_after = Pt(1)
            run = para.add_run(text)
            set_run_font(run, size=font_size, bold=True, color=WHITE)
        for ridx, row_data in enumerate(rows):
            row = table.add_row()
            set_cant_split(row)
            for i, text in enumerate(row_data):
                cell = row.cells[i]
                cell.width = Cm(widths[i])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if ridx % 2 == 1:
                    cell_shading(cell, "F2F5F8")
                para = cell.paragraphs[0]
                para.alignment = WD_ALIGN_PARAGRAPH.LEFT if i else WD_ALIGN_PARAGRAPH.CENTER
                para.paragraph_format.first_line_indent = Pt(0)
                para.paragraph_format.line_spacing = 1.1
                para.paragraph_format.space_before = Pt(1)
                para.paragraph_format.space_after = Pt(1)
                run = para.add_run(str(text))
                set_run_font(run, size=font_size, bold=(i == 0 and len(str(text)) < 12))
        # Keep all rows of a table on the same page where possible.
        for row in table.rows[:-1]:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.paragraph_format.keep_with_next = True
        self.p("", first_indent=False)
        return table

    def image(self, image_path, caption, width=15.5):
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Pt(0)
        para.paragraph_format.space_before = Pt(4)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.keep_with_next = True
        run = para.add_run()
        run.add_picture(str(image_path), width=Cm(width))
        self.caption(caption)

    def code(self, text):
        para = self.doc.add_paragraph(style="Code Block")
        shade_paragraph(para, "F2F5F8")
        run = para.add_run(text.strip("\n"))
        set_run_font(run, east="宋体", ascii_font="Consolas", size=9, color=DARK)

    # ---------- document parts ----------
    def cover(self):
        doc = self.doc
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Pt(0)
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        run = para.add_run()
        run.add_picture(str(ASSETS / "cover_banner.png"), width=Cm(15.5))

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(24)
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run("2026/2027-1学期  23级计科（校企）嵌入式方向")
        set_run_font(run, east="微软雅黑", ascii_font="Microsoft YaHei", size=14, bold=True, color=NAVY)

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(28)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run("学  生  信  息")
        set_run_font(run, east="微软雅黑", ascii_font="Microsoft YaHei", size=16, bold=True, color=GRAY)

        fields = [
            ("学生姓名", "陈XX"),
            ("学　　号", "________________"),
            ("班　　级", "________________"),
            ("专　　业", "计算机科学与技术"),
            ("实习方向", "嵌入式系统开发"),
            ("指导教师", "________________"),
            ("完成日期", "2026 年 12 月 25 日"),
        ]
        for label, value in fields:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.space_before = Pt(7)
            p.paragraph_format.space_after = Pt(7)
            run = p.add_run(f"{label}：")
            set_run_font(run, east="宋体", size=15, bold=True, color=NAVY)
            run = p.add_run(value)
            set_run_font(run, east="宋体", size=15, color=DARK)
        doc.add_page_break()

    def abstracts(self):
        doc = self.doc
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(18)
        run = p.add_run("摘  要")
        set_run_font(run, east="微软雅黑", ascii_font="Microsoft YaHei", size=18, bold=True, color=NAVY)

        abstract = (
            "针对地质样品在运输过程中的温湿度、箱门状态和位置监管需求，本文完成了一套基于嵌入式 Linux 的运输监控终端"
            "及其配套平台的实现。终端以 C11 编写，采用 POSIX 线程组织传感器采集、GPS 接收、显示、LED 指示、网络通信五个"
            "业务线程，通过 HAL 抽象同时支持模拟硬件与 FS6818/FS6818M4 板级接口。系统实现协议 V2.1 的 7E 转义、BCC 校验、"
            "BCD 编解码和消息分发，支持 0x0200 位置上报、0x0002 心跳、0x8811/8812/8813/8818/8819 平台控制及相应应答；支持 10 页数码管"
            "显示、按键 4/6 翻页、10 秒无操作自动轮播、四类 LED 状态图形，以及 GPS GGA/RMC 解析、UTC 转换、轨迹回放和近似"
            "里程累计。平台端实现终端接入、阈值下发、风扇与箱门联动、箱门长时间开启判定和轨迹监视。"
        )
        self._abstract_body(abstract)
        self._abstract_body(
            "在 Windows 11 上使用 MSVC 构建，并通过两套自动化测试验证协议编解码和终端—平台完整场景：位置、心跳、ACK、"
            "阈值、温度、箱门、风扇、电话、疲劳状态、轨迹、按键、显示超时及 GPS 故障恢复均通过，轨迹回放为 62 点。"
            "测试日志保留了 402 行终端日志和 529 行平台日志。本文同时说明 FS6818 板级接口适配方案和未进行上板验证的边界，"
            "为后续在实验板上部署提供接口说明。"
        )
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(12)
        run = p.add_run("关键词：")
        set_run_font(run, bold=True)
        run = p.add_run("嵌入式 Linux；地质样品运输；协议 V2.1；GPS；TCP；多线程；FS6818")
        set_run_font(run)
        doc.add_page_break()

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(18)
        run = p.add_run("Abstract")
        set_run_font(run, east="微软雅黑", ascii_font="Microsoft YaHei", size=18, bold=True, color=NAVY)
        english = (
            "This report presents an embedded Linux monitoring terminal and its companion platform for the transportation "
            "of geological samples. The terminal is written in C11 and uses POSIX threads to separate sensor acquisition, "
            "GPS reception, display, LED indication, and network communication. A hardware abstraction layer supports both "
            "a deterministic simulation backend and the FS6818/FS6818M4 board interfaces. The system implements Protocol "
            "V2.1 framing with 7E escaping, BCC checking, BCD conversion, position reports, heartbeats, remote control and "
            "acknowledgements. It also provides a ten-page display, a ten-second idle carousel, four LED patterns, NMEA "
            "GGA/RMC parsing, UTC conversion, route replay and approximate mileage. The platform side provides terminal "
            "access, threshold deployment, fan and door linkage, long-door detection and route monitoring. Two automated "
            "test suites passed on Windows 11 with MSVC, including a complete terminal-platform scenario and a 62-point "
            "route replay. Board-level interfaces are documented but board execution remains to be verified."
        )
        self._abstract_body(english)
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(12)
        run = p.add_run("Keywords: ")
        set_run_font(run, bold=True)
        run = p.add_run("embedded Linux; geological sample transport; Protocol V2.1; GPS; TCP; multithreading; FS6818")
        set_run_font(run)
        doc.add_page_break()

    def _abstract_body(self, text):
        p = self.doc.add_paragraph()
        run = p.add_run(text)
        set_run_font(run, size=12)

    def toc(self):
        doc = self.doc
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(18)
        run = p.add_run("目  录")
        set_run_font(run, east="微软雅黑", ascii_font="Microsoft YaHei", size=18, bold=True, color=NAVY)

        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        run = p.add_run()
        begin = OxmlElement("w:fldChar")
        begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = ' TOC \\o "1-3" \\h \\z \\u '
        separate = OxmlElement("w:fldChar")
        separate.set(qn("w:fldCharType"), "separate")
        text = OxmlElement("w:t")
        text.text = "右键单击此处并选择“更新域”生成目录"
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        run._r.append(begin)
        run._r.append(instr)
        run._r.append(separate)
        run._r.append(text)
        run._r.append(end)
        doc.add_page_break()

    def body(self):
        # 1 绪论
        self.h1("1  绪论", page_break=False)
        self.h2("1.1  实习背景与问题")
        self.p(
            "地质样品在运输途中需要保持规定的温度环境，样品箱门不得随意开启，运输车辆的位置和行驶状态也应被持续记录。"
            "传统的人工记录难以及时发现温度越界、箱门异常或通信中断，也无法在事后完整还原运输过程。将温度采集、GPS 定位、"
            "本地显示与报警、远程控制和轨迹回放集成到一台嵌入式终端上，可以在资源受限的设备上完成闭环监管。"
        )
        self.p(
            "本课题以“地质样品运输监控终端”为题，要求基于嵌入式 Linux 实现终端和配套监控平台：终端每 3 秒上报位置，"
            "每 10 秒发送心跳；平台可下发温度阈值、风扇控制、箱门报警、电话号码和疲劳状态；终端和平台按协议完成"
            "0x0200、0x0002、0x8001、0x0001 和 0x0019 等消息交互，并在本地完成显示、报警与 GPS 轨迹处理。课题覆盖了"
            "协议、线程、外设、网络和"
            "测试多个方面的知识，适合作为两周生产实习的综合训练。"
        )
        self.h2("1.2  实习目标")
        self.p(
            "（1）掌握协议 V2.1 的帧结构、转义、校验和消息体编码方法，能在真实字节流中定位并处理边界错误。"
            "（2）理解多线程程序中的共享状态、锁粒度和线程退出流程，完成采集、显示、LED 与网络线程的协作。"
            "（3）完成 NMEA-0183 GGA/RMC 语句解析、UTC 时间转换、经纬度换算和轨迹回放。"
            "（4）在 Windows 上完成可重复的模拟验收，并给出 FS6818 板级接口和交叉编译方案。"
        )
        self.h2("1.3  实习安排")
        self.table(
            "表 1-1  两周实习进度",
            ["日期", "主要任务", "产出"],
            [
                ("12 月 14 日", "阅读任务书和协议 V2.1，整理消息清单", "需求清单、协议字段表"),
                ("12 月 15 日", "实现 7E 转义、BCC、BCD 和位置消息体编解码", "protocol 模块"),
                ("12 月 16 日", "实现状态机、模拟 HAL、启动命令与配置解析", "state / hal_sim / app"),
                ("12 月 17 日", "接入 GPS NMEA 解析、UTC 转换和轨迹回放", "gps 模块、62 点轨迹"),
                ("12 月 18 日", "实现 TCP 客户端/服务端、心跳与断线重连", "net 模块"),
                ("12 月 21 日", "完成 10 页显示、按键和 4 类 LED 图形", "显示与 LED 线程"),
                ("12 月 22 日", "补充 FS6818/FS6818M4 板级 HAL 和驱动接口", "hal_linux 模块"),
                ("12 月 23 日", "编写两套自动化验收脚本并修复协议角色问题", "测试用例与日志"),
                ("12 月 24 日", "整理源码、部署说明、报告素材和答辩稿", "README、图示、文档"),
                ("12 月 25 日", "回归测试、生成验收包并核对交付文件", "最终报告与验收包"),
            ],
            [2.5, 7.0, 6.0],
        )
        self.h2("1.4  技术路线")
        self.p(
            "系统采用“应用层—服务层—系统层—硬件层”分层结构，接口只暴露必要的结构体和函数。协议层不依赖平台角色，"
            "状态层只维护业务字段，HAL 层将文件、串口、IOCTL 和内存模拟统一为读写接口。这样的划分使 Windows 上的模拟"
            "验收与 Linux 板级部署共享同一套业务代码。开发语言为 C11，Windows 使用 Winsock2，Linux 使用 POSIX 线程、"
            "termios 和 socket；构建工具为 MSVC 与 Makefile，验收脚本使用 Python 3。"
        )

        # 2 需求分析
        self.h1("2  需求分析")
        self.h2("2.1  业务场景")
        self.p(
            "运输终端安装在样品运输车辆上，通过 4G 或有线以太网接入监控平台。终端以 0x0200 消息周期上报位置，"
            "位置消息携带报警位、状态位、经纬度、海拔、速度、方向、UTC 时间和可选 TLV 字段；平台响应 0x8001，"
            "并根据 FSM 中的箱门状态进行超时判断。终端每 10 秒发送 0x0002 心跳，平台同样回 0x8001，用于确认链路存活。"
            "平台下发阈值或控制消息时，终端除 0x8819 外均以 0x0001 通用应答确认。"
        )
        self.h2("2.2  功能需求")
        self.table(
            "表 2-1  终端功能需求",
            ["功能域", "要求", "系统落点"],
            [
                ("数据采集", "温度周期采集；箱门开关信号；GPS 定位和 UTC；网络在线状态", "hal_sim / hal_linux / gps / state"),
                ("显示", "10 页数码管显示，按键 4 上一页、6 下一页，10 秒无操作自动轮播", "display_thread / state_display_text"),
                ("报警联动", "高温启动风扇并报警；低温只报警；箱门、疲劳和温度驱动蜂鸣器", "state_recompute / led_thread"),
                ("远程控制", "0x8811 箱门报警；0x8812 风扇；0x8813 电话；0x8818 疲劳；0x8819 阈值", "app_handle_device_frame"),
                ("轨迹", "uppath 命令按轨迹点逐条上报 0x0200；支持 0x0200 历史监视", "gps / app_send_position"),
                ("网络", "TCP 长连接，断线重连；位置 3 秒，心跳 10 秒；平台为服务端、终端为客户端", "net / app"),
            ],
            [2.6, 8.3, 4.6],
        )
        self.h2("2.3  协议与接口需求")
        self.p(
            "协议以 0x7E 为帧定界符，帧内数据字节 0x7E 和 0x7D 分别转义为 7D 02 和 7D 01；消息头固定 22 字节，"
            "包括消息 ID、消息体属性、6 字节 BCD 终端手机号、6 字节 BCD 终端 ID、流水号和分包字段。消息体属性低 10 位"
            "表示消息体长度，bit10~12 为加密标识（0=不加密），bit13 为分包标识（0=不分包）；当前实现不支持分包，长度超过上限或出现非法转义时直接丢弃并记录。"
            "BCC 为消息头和消息体逐字节异或，不包含帧头和转义字节。"
        )
        self.table(
            "表 2-2  主要协议消息",
            ["消息 ID", "方向", "含义", "消息体", "应答"],
            [
                ("0x0001", "平台→终端 / 终端→平台", "通用应答", "5 B", "—"),
                ("0x8001", "终端→平台 / 平台→终端", "平台通用应答", "5 B", "—"),
                ("0x0002", "终端→平台", "心跳", "0 B", "0x8001"),
                ("0x0200", "终端→平台", "位置信息上报", "28 B + TLV", "0x8001"),
                ("0x8811", "平台→终端", "箱门报警", "1 B", "0x0001"),
                ("0x8812", "平台→终端", "风扇控制", "1 B", "0x0001"),
                ("0x8813", "平台→终端", "电话号码设置", "12 B ASCII", "0x0001"),
                ("0x8818", "平台→终端", "疲劳/野外超时状态", "1 B", "0x0001"),
                ("0x8819", "平台→终端", "温度阈值设置", "4 B 有符号", "0x0019"),
                ("0x0019", "终端→平台", "阈值设置应答", "9 B", "—"),
            ],
            [2.1, 4.1, 4.1, 2.8, 2.4],
        )
        self.p(
            "0x0200 的固定体依次为报警 4 B、状态 4 B、纬度 4 B、经度 4 B、海拔 2 B、速度 2 B、方向 2 B、UTC BCD 6 B，"
            "共 28 B；可选 TLV 中 0x01/4 B 表示 0.1 km 里程，0xE1/2 B 表示带符号 0.01℃ 温度。所有多字节字段为大端序。"
            "报警位 bit2 表示疲劳/超时、bit4 表示 GNSS 故障、bit15 表示蜂鸣器；状态位 bit1 表示定位、bit22 表示箱门、"
            "bit23 表示风扇、bit24 表示继电器。"
        )
        self.h2("2.4  非功能需求")
        self.table(
            "表 2-3  非功能需求",
            ["类别", "约束", "实现方式"],
            [
                ("并发安全", "采集、显示、网络线程共享温度、GPS、报警和网络状态", "互斥锁保护状态；查询时复制快照，避免持锁做 I/O"),
                ("异常处理", "断网、非法帧、串口打开失败、GPS 丢失均不能导致进程崩溃", "返回码、超时重连、报警位和日志；帧长/BCC/BCD 严格校验"),
                ("边界", "温度阈值必须满足下限小于上限且在 -300～300℃ 内", "state_set_thresholds 校验后返回结果；无效值不覆盖原阈值"),
                ("跨平台", "Windows 上可构建验收，Linux 上可部署板级 HAL", "平台层条件编译；HAL 接口和业务层不依赖系统头文件"),
                ("可测试", "测试能独立控制时间、温度、箱门、GPS 和按键", "hal_sim 模拟设备；控制台命令注入；固定端口和日志"),
                ("可维护", "协议、状态、硬件、网络职责分离", "模块化 C 源文件；错误信息带消息 ID、seq 和原因"),
            ],
            [2.6, 6.4, 6.5],
        )
        self.h2("2.5  系统工作流程")
        self.p(
            "启动后先创建状态对象，加载轨迹和身份配置，选择 HAL/GPS 后端并启动网络。平台角色作为 TCP 服务端监听 7000 端口，"
            "终端角色作为 TCP 客户端连接 --host/--port。连接成功后终端立即上报 0x0200，平台回 0x8001；随后终端以 3 秒间隔"
            "上报位置、10 秒间隔发送心跳。平台接收位置后更新状态与轨迹缓冲区，并在位置到达时检查箱门超时；终端线程发现"
            "温度越界后更新报警位和风扇，LED 线程根据状态切换图形，显示线程根据按键和超时自动轮播。"
        )

        # 3 系统设计
        self.h1("3  系统设计")
        self.h2("3.1  总体架构")
        self.p(
            "系统分为四层：业务层负责角色分发、控制命令和业务流程；服务层负责协议、状态、GPS 和网络；系统层封装线程、"
            "互斥锁、时间、套接字和串口；硬件层提供模拟与板级两种 HAL。业务层只通过状态快照读取数据，HAL 只暴露操作"
            "语义，不在接口中暴露 Linux 设备节点。"
        )
        self.image(ASSETS / "architecture.png", "图 3-1  终端软件分层架构")
        self.h2("3.2  模块划分")
        self.table(
            "表 3-1  代码模块与职责",
            ["模块", "主要职责", "关键接口"],
            [
                ("protocol.c/.h", "帧构造/解析、转义、BCC、BCD、位置体与 TLV 编解码", "proto_build_frame / proto_parse_frame"),
                ("state.c/.h", "共享状态、报警位、状态位、温度阈值、显示文本和显示页", "state_recompute / state_set_* / state_display_text"),
                ("gps.c/.h", "模拟轨迹、NMEA 串口解析、UTC 转换、里程累计", "gps_init / gps_poll / gps_get / gps_next_route"),
                ("hal.c/.h", "模拟与 Linux 后端的选择和统一操作接口", "hal_ops_t / hal_init"),
                ("hal_sim.c", "温度、箱门、按键、GPS/网络状态的可控模拟", "hal_sim_ops"),
                ("hal_linux.c", "FS6818/FS6818M4 LED、数码管、按键、温度、风扇/蜂鸣器", "hal_linux_ops / linux_hw_init"),
                ("net.c/.h", "TCP 服务端/客户端、收发、重连和错误处理", "net_open_connection / net_send_frame / net_recv_frame"),
                ("app.c/.h", "启动、线程管理、协议分发、控制台命令和业务联动", "app_main / app_handle_*_frame"),
                ("os.c/.h", "跨平台互斥锁、线程、时间和串口关闭", "os_thread_start / os_now_ms"),
            ],
            [3.5, 8.4, 3.6],
        )
        self.h2("3.3  线程模型")
        self.table(
            "表 3-2  线程划分",
            ["线程", "周期/触发", "职责", "退出方式"],
            [
                ("控制台主线程", "阻塞 read(stdin)", "解析 help/info/uppath/sim/quit 等命令", "收到 quit 或 EOF 后设置退出标志并 join"),
                ("传感器线程", "默认 200 ms", "读取 HAL 温度、箱门、网络并更新 state", "检查退出标志，释放 HAL 后退出"),
                ("GPS 线程", "默认 200 ms", "轮询 GPS，更新定位、卫星数和 UTC", "gps_shutdown 关闭串口并退出"),
                ("显示线程", "20 ms", "按键 4/6 翻页；10 秒无操作进入 3 秒/页轮播", "退出标志置位，关闭显示"),
                ("LED 线程", "10 ms 分段", "启动/报警/故障/正常四类图形", "按段检查退出，关闭全部 LED"),
                ("网络线程", "200 ms 重连", "建链、收帧、心跳/位置计时、发送应答", "关闭 socket，退出循环"),
            ],
            [3.2, 2.8, 6.4, 3.1],
        )
        self.p(
            "线程之间不传递所有权复杂的消息，而是以状态对象为汇聚点：采集和 GPS 线程写入状态，显示和 LED 线程读取快照，"
            "网络线程从状态构造字节流。互斥锁只保护字段复制和一致性更新，不在持锁期间调用网络、串口或 STDOUT。退出时用"
            "标志位通知线程，并在收尾阶段 join；若线程启动阶段失败，已启动的线程会被逐个 join，避免访问未初始化句柄。"
        )
        self.h2("3.4  状态机与业务规则")
        self.p(
            "温度有效时，高于上限置温度报警并自动开风扇；低于下限只置温度报警，不启动制冷风扇；回到阈值内自动解除。"
            "箱门报警采用“平台请求 + 箱门实际状态”的组合：平台下发 0x8811 后终端请求报警，只有箱门实际打开时才置位；"
            "箱门关闭会清除请求。箱门长时间开启由平台根据 0x0200 状态位计时，超时后自动下发 0x8811，并在关闭后下发解除。"
            "疲劳状态、高温、箱门报警都会驱动蜂鸣器，报警位与状态位由 recompute_locked 一次性计算，避免多个函数各自维护位图。"
        )
        self.code(
            "static void recompute_locked(geo_state_t *s)\n"
            "{\n"
            "    s->temp_alarm = s->temp_valid &&\n"
            "        (s->temp_x100 > s->temp_max_x100 || s->temp_x100 < s->temp_min_x100);\n"
            "    s->fan_temp_auto = s->temp_valid && s->temp_x100 > s->temp_max_x100;\n"
            "    s->fan_on = s->fan_temp_auto || s->fan_manual;\n"
            "    s->door_alarm = s->door_alarm_requested && s->door_open;\n"
            "    s->buzzer_on = s->temp_alarm || s->door_alarm || s->fatigue_alarm;\n"
            "    s->alarm_bits = 0;\n"
            "    if (s->fatigue_alarm) s->alarm_bits |= (1UL << 2);\n"
            "    if (!s->gps_available || !s->gps_fix) s->alarm_bits |= (1UL << 4);\n"
            "    if (s->buzzer_on) s->alarm_bits |= (1UL << 15);\n"
            "}"
        )
        self.p(
            "显示页共 10 项：温度、箱门、风扇、蜂鸣器、温度上限、温度下限、GPS 定位、网络、累计里程、报警汇总。"
            "由于实验驱动只能显示数字、字母和少量符号，状态文本被映射为整数或单个字符：温度为两位整数加单位符号，"
            "上限/下限使用两位整数，GPS/网络用 0/1，里程用三位整数；FS6818M4 的七段数码管不支持负号时可以显示为 A 提示。"
            "这种限制在 4.4 节和 5.4 节说明。"
        )
        self.table(
            "表 3-3  关键状态位和报警位",
            ["类型", "位", "含义", "置位条件"],
            [
                ("报警", "bit2", "疲劳/野外超时", "平台 0x8818 下发非 0"),
                ("报警", "bit4", "GNSS 故障", "GPS 不可用或未定位"),
                ("报警", "bit15", "蜂鸣器", "温度/箱门/疲劳任一报警"),
                ("状态", "bit1", "定位", "GPS 可用且已定位"),
                ("状态", "bit22", "箱门", "箱门打开"),
                ("状态", "bit23", "风扇", "高温自动或手动风扇"),
                ("状态", "bit24", "继电器", "预留/扩展为板级继电器"),
            ],
            [2.1, 1.7, 4.0, 7.7],
        )
        self.table(
            "表 3-4  显示页与按键操作",
            ["页码", "显示内容", "说明"],
            [
                ("1", "温度", "如 20 或 -10；无效时显示空白"),
                ("2", "箱门", "0=关，1=开"),
                ("3", "风扇", "0=停，1=转"),
                ("4", "蜂鸣器", "0=静，1=响"),
                ("5", "温度上限", "两位整数，默认 12.5℃"),
                ("6", "温度下限", "两位整数，默认 -6.0℃"),
                ("7", "GPS 定位", "0=未定位，1=已定位"),
                ("8", "网络", "0=断开，1=在线"),
                ("9", "累计里程", "三位整数，模拟/串口累计"),
                ("10", "报警汇总", "0=正常，1=有报警；按键 4/6 翻页"),
            ],
            [1.7, 4.8, 9.0],
        )
        self.h2("3.5  网络与角色")
        self.p(
            "协议明确平台为 TCP 服务端、终端为 TCP 客户端。初始版本在默认值和测试启动顺序上把两者写反，导致平台收到位置后"
            "无法用正确的 0x8001 应答，测试还把“设备端收到平台消息”误当成成功。验收时通过比对协议角色、日志方向、"
            "消息 ID 和平台状态最终修正：平台使用 listen，终端使用 connect；启动顺序改为先平台后终端；测试服务端读取并校验"
            "终端的 0x0001，终端读取并校验平台的 0x8001。这个缺陷说明仅凭“进程能否互发”不足以证明协议正确，必须核对角色、"
            "消息类型和应答路径。"
        )
        self.image(ASSETS / "deployment.png", "图 3-2  部署拓扑与数据流")
        self.h2("3.6  显示与 LED 设计")
        self.table(
            "表 3-5  LED 状态与图形",
            ["模式", "触发", "图形（绿/红/蓝）", "周期规则"],
            [
                ("启动", "启动后前 500 ms，仅一次", "绿", "亮 200 ms，灭 300 ms"),
                ("报警", "温度/箱门/疲劳任一项报警", "红红绿绿蓝蓝蓝", "每段 100 ms，间隔 50 ms"),
                ("故障", "无网或无 GPS 定位", "红绿蓝", "每色 300 ms，间隔 200 ms"),
                ("正常", "以上条件均不成立", "绿", "亮 200 ms，灭 1000 ms"),
            ],
            [2.2, 6.2, 4.2, 4.0],
        )
        self.p(
            "LED 由独立线程按 10 ms 步进切换，优先级为启动 > 报警 > 故障 > 正常，所以启动结束后若存在报警会立即进入红色图形。"
            "模拟 HAL 以日志输出“亮/灭”序列，Linux HAL 则写 `/sys/class/leds/ledN/brightness`；电平极性由驱动决定，"
            "适配层内部处理有效电平，不在业务层出现“0 表示亮”的平台细节。"
        )

        # 4 实现
        self.h1("4  系统实现")
        self.h2("4.1  协议层实现")
        self.p(
            "编码时先填充 22 B 消息头、消息体和 BCC，再对 0x7E/0x7D 做转义并加首尾 0x7E。解码先做帧定界和反转义，"
            "然后在 2400 B 缓冲区上校验长度、属性位、分包位、BCD 合法性和 BCC，最后按消息 ID 复制消息体。长度上限同时受"
            "协议 1023 B 和本地 GEO_MAX_BODY 约束，防止超长帧导致栈/缓冲区问题。"
        )
        self.code(
            "int proto_build_frame(const proto_identity_t *id, uint16_t msg_id, uint16_t seq,\n"
            "                      const uint8_t *body, size_t body_len,\n"
            "                      uint8_t *out, size_t out_cap)\n"
            "{\n"
            "    /* 22 B header + body + 1 B BCC; 0x7E/0x7D escaped */\n"
            "    proto_put_u16(raw + 0, msg_id);\n"
            "    proto_put_u16(raw + 2, (uint16_t)body_len);\n"
            "    memcpy(raw + 4, id->phone, 6);\n"
            "    memcpy(raw + 10, id->terminal_id, 6);\n"
            "    proto_put_u16(raw + 16, seq);\n"
            "    raw[raw_len - 1] = cs;\n"
            "}"
        )
        self.p(
            "位置消息体的 28 B 固定字段后依次追加 TLV，0x01/4 B 里程和 0xE1/2 B 温度。解码时要求先有完整固定体，"
            "再按“ID + 长度 + 值”逐个走完，遇到截断、未知长度越界或非法温度直接返回失败。0x0200 关联的 seq、终端手机号、"
            "终端 ID 全部保留，平台可用它们回 0x8001 应答并定位是哪一次上报。"
        )
        self.image(ASSETS / "protocol_frame.png", "图 4-1  V2.1 协议帧与 0x0200 位置消息体")
        self.h2("4.2  GPS 与轨迹")
        self.p(
            "GPS 后端有两种模式：模拟后端按 data/route_museum_to_cugb.txt 的 62 个点循环产生经纬度、海拔、速度、方向和里程；串口后端"
            "监听 NMEA-0183 GGA/RMC 语句。GGA 提供时间、经纬度、卫星数、海拔和定位质量，RMC 提供日期、速度和航向；"
            "程序校验 `$` 后的异或校验和，把 ddmm.mmmm 转换为十进制度，把 UTC 时间转换为本地日期字段，并用"
            "两次位置之间的球面近似距离累加里程。相同历元的 GGA/RMC 可能在一秒内多次触发，故 400 ms 内不重复累计。"
        )
        self.p(
            "平台执行 uppath 时，终端逐点调用 gps_next_route 取点，按 0x0200 发送，平台的日志回调把它们加入轨迹缓冲区；"
            "发送结束后输出“成功=62 解析=62”的命令行摘要。该过程不引入新的 0x8400 消息，保持与 V2.1 位置消息一致。"
        )
        self.h2("4.3  终端与平台控制流程")
        self.p(
            "终端收到 0x8811 后置“箱门报警请求”，只有箱门实际打开才会使报警位 bit15 置位；箱门关闭时清除请求并自动解除。"
            "如果平台在箱门持续打开 10 秒后没有收到关闭，平台按自身位置回调中的状态位计时，自动下发 0x8811 开报警，"
            "箱门恢复关闭后再下 0x8811 解除。这种“平台判定 + 终端执行”的方式避免终端在断网期间误判，也让平台保留完整的"
            "监管记录。风扇控制采用“自动或手动”：平台 0x8812 只改手动位，高温自动位仍独立生效，因此平台不能绕过温度"
            "保护关闭高温风扇。"
        )
        self.p(
            "0x8819 阈值消息使用两个有符号 16 位值，单位为 0.01℃，平台回复 0x0019 的 9 字节体包含应答流水号、应答消息 ID、"
            "结果、当前上限和当前下限；其他控制消息回复 0x0001 的 5 字节体。通用应答中的 result 为 0 表示成功，非 0 表示"
            "失败或消息体非法。平台收到 0x0001 后也会记录被应答的消息 ID 和 seq，形成闭环。"
        )
        self.h2("4.4  FS6818 板级适配")
        self.p(
            "板级初始化和设备探测位于 hal_linux.c。程序通过 --hal sim|linux 选择后端，Linux 后端再按 FS6818B、FS6818M4 的顺序探测："
            "FS6818B 使用 3 颗状态 LED、/dev/zlg7290、DHT11、/dev/beep、PWM 蜂鸣器、/dev/light_E 和 /dev/dc_motor；"
            "FS6818M4 使用 RGB LED、/dev/zlg72xx、LM75、/dev/beep、/dev/relay、/dev/dc_motor 和同一光电开关路径。"
            "关键接口如下表。"
        )
        self.table(
            "表 4-1  FS6818 板级接口",
            ["对象", "设备/路径", "操作"],
            [
                ("LED", "/sys/class/leds/led1..3/brightness", "写 0/1；B 高有效，M4 三色灯 0=亮，1=灭"),
                ("数码管与按键", "/dev/zlg7290 或 /dev/zlg72xx", "ioctl SET_VAL 写 8 B；ioctl GET_KEY 读键值"),
                ("温度", "/dev/dht11 或 i2c-2 0x4f（LM75）", "DHT11 read 4 B；LM75 经 I2C_RDWR 读 2 B（0.5℃）"),
                ("蜂鸣器", "/dev/beep 或 /sys/devices/platform/pwm/pwm.2", "ioctl BEEP_ON/OFF 或写 PWM 周期/占空比"),
                ("箱门", "/dev/light_E", "read 1 B，遮光值为 0/1（由 GEO_DOOR_INVERT 指定）"),
                ("风扇", "/dev/dc_motor、/dev/relay 或 GPIO", "ioctl DC_MOTOR_ON/OFF、RELAY_ON/OFF 或 sysfs"),
            ],
            [2.5, 6.4, 6.6],
        )
        self.p(
            "探测不到的外设会输出警告并将对应状态标记为无效，避免把缺失的温度当作 0℃；设置 GEO_LINUX_STRICT=1 可让初始化"
            "直接失败。当前工作机没有 FS6818 实验板，板级代码仅通过设备节点和示例驱动的接口核对，未完成真实上板验收；"
            "答辩和报告中需要明确这一边界，不能把模拟通过等同于硬件通过。"
        )
        # 5 测试
        self.h1("5  系统测试")
        self.h2("5.1  测试环境与方法")
        self.p(
            "测试在 Windows 11 专业版、Visual Studio 2026 Build Tools（18.6.11822.322）、Python 3.14.5 下进行。`scripts/build_windows.bat` 负责编译，"
            "`tests/run_tests.py` 依次执行协议编解码测试和完整终端—平台场景。模拟 HAL 通过控制台命令控制温度、箱门、按键和"
            "GPS 状态；网络使用本机回环和随机空闲端口；平台先启动并监听，终端随后连接。测试失败时 subprocess 返回非零，"
            "结束时输出 PASS/returncode。"
        )
        self.h2("5.2  测试用例")
        self.table(
            "表 5-1  自动化测试用例",
            ["编号", "测试内容", "主要断言", "结果"],
            [
                ("T01", "协议编解码", "0x0200 长度、字段、TLV、BCD；0x8811 解析与 0x0001 应答", "通过"),
                ("T02", "连接与心跳", "平台监听成功；终端 0x0200/0x0002 送达；平台回 0x8001", "通过"),
                ("T03", "温度阈值与高温", "阈值 15/-5 生效；20℃触发风扇、蜂鸣器和报警 LED", "通过"),
                ("T04", "低温保护", "-10℃触发报警但不启动风扇；回 5℃自动恢复", "通过"),
                ("T05", "风控/电话/疲劳", "0x8812/8813/8818 被接收并回 0x0001；相关状态生效", "通过"),
                ("T06", "箱门超时", "门开 2 秒后平台自动下发 0x8811；门关后自动解除", "通过"),
                ("T07", "轨迹回放", "uppath 成功发送 62 点，平台解析 62 点", "通过"),
                ("T08", "本地显示", "按键 6 翻页；10 秒无操作进入自动轮播", "通过"),
                ("T09", "GPS 故障与恢复", "GPS off 时故障 LED 和报警位；(on) 后恢复", "通过"),
                ("T10", "LED 图形", "启动/正常/报警/故障图形按优先级切换", "通过"),
            ],
            [1.3, 4.4, 7.3, 2.1],
        )
        self.h2("5.3  测试结果")
        self.image(ASSETS / "console_evidence.png", "图 5-1  自动验收日志节选")
        self.table(
            "表 5-2  日志证据统计",
            ["指标", "终端日志", "平台日志"],
            [
                ("行数", "402", "529"),
                ("0x0200 上报", "37 条", "对应接收并解析"),
                ("0x0002 心跳", "18 条", "对应接收"),
                ("0x8001 应答", "115 条", "平台发送"),
                ("最终测试摘要", "2/2 套件 PASS，returncode=0", "—"),
            ],
            [4.6, 6.5, 4.4],
        )
        self.p(
            "从日志可见，0x8001 应答持续到达终端，说明平台侧确实以通用应答确认了位置和心跳；异常温度下 LED 切换为报警图形，"
            "风扇、蜂鸣器和状态位同步变化；GPS 断开后报警位和故障 LED 生效，恢复后回到正常。需要强调的是，测试运行使用的是"
            "模拟 HAL，不能替代 FS6818 上板测试；但协议、状态机、线程协作和平台流程已经形成可重复执行的验收闭环。"
        )
        self.h2("5.4  边界与限制")
        self.p(
            "FS6818/FS6818M4 尚未上板验证，GPS 仅解析 GGA/RMC，箱门超时依赖 3 秒位置上报；协议为课程 V2.1 裁剪版。"
        )

        # 6 部署
        self.h1("6  部署与运行")
        self.h2("6.1  编译")
        self.p(
            "Windows 下进入项目根目录执行 `scripts\\build_windows.bat`，生成 `build\\geo-term.exe`。程序依赖 Winsock2、"
            "Windows 线程和标准 C 库，不依赖第三方运行时。Linux 下使用 Makefile 交叉编译，将 CC 设为 arm-linux-gnueabihf-gcc，"
            "并确保工具链、libpthread 和 libm 可用；目标板需准备 zlg7290/zlg72xx、DHT11/LM75、光电开关、直流电机/继电器和 LED 驱动。"
        )
        self.h2("6.2  运行参数")
        self.p(
            "公共参数为 `--role device|platform`、`--host`、`--port`、`--phone`、`--terminal-id`、`--hal sim|linux`、"
            "`--gps sim|serial`、`--route data/route_museum_to_cugb.txt`、`--gps-port`、`--gps-baud` 和 `--door-timeout`。默认平台是 TCP "
            "服务端，终端是客户端；平台默认监听 7000，终端默认连接 127.0.0.1:7000。模拟验收时加上 `--hal sim --gps sim`。"
        )
        self.h2("6.3  验收命令")
        self.code(
            "scripts\\build_windows.bat\n"
            "C:\\Python314\\python.exe tests\\run_tests.py\n"
            "\n"
            "# 两个独立窗口\n"
            "build\\geo-term.exe --role platform --host 127.0.0.1 --port 7000\n"
            "build\\geo-term.exe --role device --host 127.0.0.1 --port 7000 --hal sim --gps sim\n"
            "\n"
            "# 平台控制台\n"
            "threshold 15 -5\n"
            "uppath\n"
        )
        self.p(
            "平台启动后应显示“TCP server listening”，终端显示“NET connected”。终端 `info` 可查看身份、HAL/GPS/网络后端和"
            "当前状态，`help` 列出所有模拟命令，`quit` 结束全部线程并关闭连接。"
        )

        # 7 总结
        self.h1("7  总结与展望")
        self.h2("7.1  工作总结")
        self.p(
            "本次实习完成了从需求、协议、线程、外设、网络到自动化验收的完整链路。相较只验证“能连上、能收消息”，本课题最大的"
            "收获是建立了可核对的证据意识：每个断言都对应具体的消息方向、seq、状态位和日志字段；测试失败时按日志时间线和"
            "协议手册逐层定位，最终发现并修正了默认网络角色与测试断言方向的问题。HAL 的引入使业务代码不依赖系统设备节点，"
            "模拟验收和板级实现可以共享同一套状态机和协议层。"
        )
        self.p(
            "在文档和 AI 工具的辅助下，实习期间完成了代码、自动化测试、部署说明、报告和答辩材料的整理。AI 使用范围、"
            "提示词和人工核对过程单独记录在《AI 使用记录》中；所有测试结果均来自本机实际执行，未将模拟结果描述为板测结果。"
        )
        self.h2("7.2  不足与改进")
        self.p(
            "后续可在真实 FS6818 上完成设备树、驱动加载和 4G 模组拨号，增加 CAN/RS485 传感器接入，进一步完善温度小数显示方案；"
            "协议层可加入分包、加密和注册流程；状态层可把轮询改为条件变量或事件通知，降低网络与显示线程的空转；测试可引入"
            "持续集成，在 Linux 交叉编译环境中自动执行板级接口的编译和模拟回归。"
        )

        # references
        self.h1("参考文献")
        refs = [
            "W. Richard Stevens, Stephen A. Rago. Advanced Programming in the UNIX Environment[M]. 3rd ed. Upper Saddle River: Addison-Wesley, 2013.",
            "Brian W. Kernighan, Dennis M. Ritchie. The C Programming Language[M]. 2nd ed. Englewood Cliffs: Prentice Hall, 1988.",
            "National Marine Electronics Association. NMEA 0183 Standard for Interfacing Marine Electronic Devices[S]. Version 4.10, 2012.",
            "华清远见嵌入式学院. FS6818 嵌入式 Linux 实验指导手册[Z]. 课程资料, 2026.",
            "Quectel. EC20 R2.1 LTE 模块硬件设计手册[Z]. 2017.",
            "课程组. 课题二“地质样品运输监控终端”任务书与协议 V2.1 规范[Z]. 2026.",
            "Linux man-pages project. pthreads(7), termios(3), tcp(7)[EB/OL]. 2024.",
        ]
        for i, ref in enumerate(refs, 1):
            p = self.doc.add_paragraph(style="Reference Item")
            run = p.add_run(f"[{i}]  {ref}")
            set_run_font(run, size=10.5)

        # appendix
        self.h1("附录 A  主要文件与验收命令")
        self.p(
            "项目根目录下 `src/` 为 C 源码，`tests/` 为自动化测试，`data/route_museum_to_cugb.txt` 为 62 点模拟轨迹，`results/` 保存验收日志，"
            "`docs/` 保存报告、PPT、日志和图片，`scripts/` 保存构建与文档生成脚本。提交前需补全日志和报告封面中的姓名、"
            "学号、班级和指导教师，并在实际答辩环境中展示 `tests\\run_tests.py` 的 PASS 结果。"
        )
        self.code(
            "geo-terminal/\n"
            "  src/            协议、状态、GPS、网络、HAL、业务与主程序\n"
            "  tests/          协议测试与终端—平台验收脚本\n"
            "  data/           模拟轨迹\n"
            "  results/        自动化测试日志\n"
            "  docs/           报告、PPT、日志、AI 使用记录与图片\n"
            "  scripts/        构建、图示生成、文档生成脚本\n"
        )
        self.p(
            "报告中的测试数据来自 2026 年 12 月 25 日的本机运行；在另一台机器复核时，端口由测试脚本自动选择，"
            "日志中显示的端口号可能不同，不影响结论。"
        )

        # acknowledgement
        self.h1("致  谢")
        self.p(
            "感谢课程指导教师在协议规范、硬件接口和验收方法上的指导，感谢实验室提供的 FS6818 实验资料和驱动示例，"
            "感谢同学在联调、代码复查和文档校对中的帮助。也感谢 AI 编程工具在代码审阅、测试用例构思和文档排版方面提供的"
            "辅助，具体使用过程已如实记录。"
        )


def main():
    report = Report()
    report.cover()
    report.abstracts()
    report.toc()
    report.body()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    report.doc.save(OUT)
    print(f"generated: {OUT}")


if __name__ == "__main__":
    main()
