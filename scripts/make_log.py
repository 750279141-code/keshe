# -*- coding: utf-8 -*-
"""Fill the course internship-log template for 课题二."""
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = Path(r"D:\实习\06--生产实习--实习日志---------学生(1).docx")
OUT = ROOT / "docs" / "学生实习日志_课题二.docx"

NAME = "陈XX"
STUDENT_ID = "________"
CLASS_NAME = "________"
SERIAL = "________"
TOPIC = "地质样品运输监控终端（课题二）"

RECORDS = [
    {
        "date": "2026年12月14日",
        "weekday": "星期一",
        "content": (
            "领取课题二任务书，通读《地质样品运输监控终端》要求、协议 V2.1 和数据指令文档；"
            "梳理终端与平台的角色、7E 帧结构、22 字节消息头、BCC 校验、BCD 手机号和终端 ID、"
            "流水号，以及 0x0200 位置体和 0x8811～0x8819 控制命令；用示例帧逐字段解码，"
            "核对方向、时间、附加项 0x01 里程和 0xE1 温度，整理出消息清单。"
        ),
        "understanding": (
            "协议与示例帧是程序行为的主要依据，必须先明确消息方向、字段长度和字节序；"
            "文档说明与示例帧不一致时要用字节逐项交叉验证，不能只凭文字想当然。"
        ),
        "reflection": (
            "先把消息清单和字段表整理出来，比直接写代码更稳，也为后面的编解码和测试用例提供了统一基准。"
        ),
    },
    {
        "date": "2026年12月15日",
        "weekday": "星期二",
        "content": (
            "实现 protocol.c/h：完成 7E 转义与反转义、BCC 计算、BCD 编码、帧构造与解析，"
            "编写 16/32 位大端读写、0x0200 位置体以及 0x0001、0x8001、0x0019 应答构造；"
            "用课程示例帧和自造 0x8811 帧做逐字节测试，核对帧长、消息体长度和校验码。"
        ),
        "understanding": (
            "解析必须先检查长度、边界和属性位，再反转义、校验并读取消息体；"
            "对截断帧、非法转义和错误校验码应直接拒绝。0x0200 的可选 TLV 要按“ID+长度+值”逐个判断。"
        ),
        "reflection": (
            "底层协议适合先用独立脚本测试再接业务；一个字节的偏移错误在联调时会被放大，越早验证越省时间。"
        ),
    },
    {
        "date": "2026年12月16日",
        "weekday": "星期三",
        "content": (
            "设计 state 状态对象，统一维护温度上下限、温度有效性和越界报警、箱门、风扇自动/手动、"
            "蜂鸣器、疲劳、GPS 和网络状态；实现 HAL 抽象、模拟后端和命令行入口。"
            "验证高温触发蜂鸣器并启动降温风扇、低温只报警不启动风扇、温度回到阈值内自动解除等规则。"
        ),
        "understanding": (
            "业务状态应集中计算，不能让各线程各自维护报警位；温度报警和风扇动作要区分，"
            "共享状态要用互斥锁保护，查询时复制快照，避免持锁做 I/O。"
        ),
        "reflection": (
            "模拟 HAL 让没有实验板时也能复现边界条件，但模拟通过只能说明业务规则写对，"
            "不能代替真实硬件的时序、有效电平和驱动验证。"
        ),
    },
    {
        "date": "2026年12月17日",
        "weekday": "星期四",
        "content": (
            "实现 GPS 后端：模拟模式读取 62 点博物馆到地大轨迹并循环输出经纬度、海拔、速度和航向；"
            "串口模式解析 GGA/RMC 的校验和、度分坐标、UTC 时间和定位质量；"
            "处理轨迹日期时间向 UTC 的转换，增加串口波特率参数和按相邻有效点累计里程的近似计算。"
        ),
        "understanding": (
            "NMEA 的经纬度是度分格式，必须换算为十进制度；GGA 与 RMC 的信息来源不同，"
            "同一秒的多种语句要防止重复累计里程；串口失联后应明确置为未定位，不能一直沿用旧位置。"
        ),
        "reflection": (
            "轨迹回放和真实串口共用同一套上层接口，使模拟验收可以覆盖解析与状态更新；"
            "默认 115200 波特率、400ms 去重等细节需要在运行说明中写清楚。"
        ),
    },
    {
        "date": "2026年12月18日",
        "weekday": "星期五",
        "content": (
            "实现 net.c 的 TCP 连接、收发缓冲和断线重连；根据协议确定平台为服务端、终端为客户端；"
            "用两个独立进程联调，验证连接后立即上报 0x0200、定时位置与 10 秒心跳、平台回 0x8001、"
            "控制命令回 0x0001，并检查一次 recv 只收到半帧时的重组。"
        ),
        "understanding": (
            "TCP 是字节流，一次接收不保证一个完整帧，必须按 7E 边界缓存；"
            "仅“能连上、能收发”不足以证明协议正确，还要核对 listen/connect 角色、消息 ID、流水号和应答方向。"
        ),
        "reflection": (
            "联调时先看日志中的 TX/RX、seq 和消息类型，再沿时间线定位问题，比盲目改代码有效；"
            "这次核对也让我理解了测试断言必须检查协议语义。"
        ),
    },
    {
        "date": "2026年12月21日",
        "weekday": "星期一",
        "content": (
            "组织终端和平台线程：主线程等待命令行，传感器线程周期采集温度与箱门，GPS 线程更新定位，"
            "显示线程处理按键 4/6 翻页及 10 秒无操作自动轮播，LED 线程输出四种状态图形，"
            "网络线程负责收发。验证按键时控制台输出页码、类型和数值，自动轮播时不打印。"
        ),
        "understanding": (
            "7 段数码管只能显示有限字符，字母、汉字和小数点不能直接显示，显示层需要把状态映射为整数或简短符号；"
            "线程退出要靠标志位并逐一 join，不能用强制终止。"
        ),
        "reflection": (
            "显示、LED 等周期任务要避免阻塞；通过统一的业务状态，显示、指示灯和网络可以各取所需，"
            "不必彼此直接依赖。"
        ),
    },
    {
        "date": "2026年12月22日",
        "weekday": "星期二",
        "content": (
            "核对 FS6818B/FS6818M4 驱动接口，补齐 hal_linux.c 自动探测：zlg7290/zlg72xx 键盘数码管、"
            "DHT11/LM75 温度、light_E 光电开关、beep/PWM 蜂鸣器、dc_motor/relay 风扇和 led 状态灯；"
            "处理 LED 极性、门传感器反相、七段显示负号等差异，加入 GEO_* 环境变量覆盖与 strict 模式。"
        ),
        "understanding": (
            "板级适配不能只按引脚表写，设备节点、ioctl 命令、有效电平和可显示字符都要从 rootfs 驱动样例核对；"
            "本机没有实验板，只能完成接口核对和编译检查，报告中必须说明尚未上板验证。"
        ),
        "reflection": (
            "硬件抽象的价值在于把差异限制在 HAL，而不是侵入业务层；对无法实测的部分要如实标注，"
            "不能用模拟结果冒充硬件通过。"
        ),
    },
    {
        "date": "2026年12月23日",
        "weekday": "星期三",
        "content": (
            "编写 Python 协议测试和端到端验收脚本：独立实现 7E 转义、BCC、BCD，校验 0x0200、0x8001、"
            "0x8811/0x0001；启动平台与终端两个进程，覆盖阈值下发、高温/低温柔报警、箱门长开自动 0x8811、"
            "风扇/电话/疲劳控制、62 点 uppath、按键翻页与 10 秒轮播、GPS 丢失与恢复。"
        ),
        "understanding": (
            "测试不能只断言“进程活着”，要检查帧类型、方向、seq 和字段值；心跳帧无消息体，"
            "只有 22 字节头、1 字节 BCC 和两个 7E 标志，共 25 字节，原最小帧长设置过大会丢帧。"
        ),
        "reflection": (
            "联调中发现的协议角色写反和心跳长度问题，都说明细节必须靠证据核对；"
            "保留失败日志、定位过程和修复记录，比只留下“通过”结论更有价值。"
        ),
    },
    {
        "date": "2026年12月24日",
        "weekday": "星期四",
        "content": (
            "整理 README、目录和脚本，补充 Windows/Linux 构建、运行参数、控制台命令、FS6818 驱动节点、"
            "协议要点和已知限制；生成架构图、协议图、部署图和测试截图；撰写学生实习报告，"
            "记录需求、设计、关键代码、测试结果和不足；同步整理 AI 使用记录。"
        ),
        "understanding": (
            "交付文档中的路径、参数、消息 ID 和硬件节点必须与源码一致；报告要区分已实测的模拟环境"
            "和仅做接口核对的板级代码。AI 可以帮助查漏和排版，但结论必须由日志和源码验证。"
        ),
        "reflection": (
            "把图、日志和报告对应起来后，答辩时更容易说明设计取舍；文档不是最后补的附属品，"
            "而是检查交付完整性的过程。"
        ),
    },
    {
        "date": "2026年12月25日",
        "weekday": "星期五",
        "content": (
            "进行最后一次回归：重新运行两套自动化测试，核对 0x0200/0x0002/0x8001/0x0001/0x0019 日志，"
            "检查温度、箱门、风扇、蜂鸣器、LED、按键/轮播和 GPS 故障恢复；更新报告目录和页码，"
            "生成答辩 PPT，补齐验收说明与源码包，准备推送到 GitHub。"
        ),
        "understanding": (
            "最终交付前要按清单逐项核对，尤其是版本、路径、日期、姓名和学号等占位信息不能漏；"
            "自动化测试只能证明程序在模拟输入下的行为，报告与答辩必须明确未完成真实 FS6818 上板。"
        ),
        "reflection": (
            "这次实习把协议、线程、设备接口和文档串成了一条完整链路；最大的收获是遇到问题时"
            "先定位证据和时间线，而不是凭感觉修改。后续还需要在真实硬件上验证驱动和网络环境。"
        ),
    },
]


def set_run_font(run, size=10.5, bold=False, east_asia="宋体"):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), east_asia)


def remove_paragraph(paragraph):
    el = paragraph._element
    el.getparent().remove(el)


def clear_page_breaks(paragraph):
    # Remove explicit page-break runs without touching ordinary text or line breaks.
    for br in list(paragraph._element.iter(qn("w:br"))):
        if br.get(qn("w:type")) == "page":
            parent = br.getparent()
            parent.remove(br)


def reset_cell_paragraphs(cell, texts, size=12, bold_prefix=False):
    """Replace a cell's paragraphs with one paragraph per entry."""
    for p in list(cell.paragraphs)[1:]:
        remove_paragraph(p)
    p = cell.paragraphs[0]
    p.clear()
    for i, (text, label) in enumerate(texts):
        if i:
            p = cell.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.1
        if label:
            r = p.add_run(label)
            set_run_font(r, size=size, bold=True)
        r = p.add_run(text)
        set_run_font(r, size=size, bold=False)


def set_single_cell(cell, text, size=12, bold=False, align=None):
    for p in list(cell.paragraphs)[1:]:
        remove_paragraph(p)
    p = cell.paragraphs[0]
    p.clear()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    set_run_font(r, size=size, bold=bold)


def fill_record(content_cell, record):
    # Replace the template's empty content area while restoring its heading.
    for p in list(content_cell.paragraphs)[1:]:
        remove_paragraph(p)
    label_para = content_cell.paragraphs[0]
    label_para.clear()
    label_para.paragraph_format.space_before = Pt(0)
    label_para.paragraph_format.space_after = Pt(2)
    label_para.paragraph_format.line_spacing = 1.0
    r = label_para.add_run("实习记录（实习内容、认识、体会）")
    set_run_font(r, size=11, bold=True)

    for label, key in (("实习内容：", "content"), ("认识：", "understanding"), ("体会：", "reflection")):
        p = content_cell.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.1
        r = p.add_run(label)
        set_run_font(r, size=10.5, bold=True)
        r = p.add_run(record[key])
        set_run_font(r, size=10.5, bold=False)


def main():
    doc = Document(str(TEMPLATE))
    doc.core_properties.title = "2026/2027-1学期23级计科（校企）嵌入式方向生产实习日志"
    doc.core_properties.author = "学生"
    doc.core_properties.last_modified_by = "学生"

    # Clean page structure: title paragraphs start pages; remove empty separator paragraphs.
    titles = [p for p in doc.paragraphs if "生产实习日志" in p.text]
    if len(titles) != 5:
        raise RuntimeError("expected 5 log titles, got %d" % len(titles))
    for p in doc.paragraphs:
        clear_page_breaks(p)
    for i, p in enumerate(titles):
        p.paragraph_format.page_break_before = i > 0
    for p in list(doc.paragraphs):
        if not p.text.strip() and not p._element.xpath(".//w:drawing"):
            remove_paragraph(p)

    tables = list(doc.tables)
    if len(tables) != 5:
        raise RuntimeError("expected 5 log tables, got %d" % len(tables))

    for ti, table in enumerate(tables):
        # Header row: four independent cells.
        header = [("姓名：" + NAME), ("学号：" + STUDENT_ID),
                  ("班级：" + CLASS_NAME), ("序号：" + SERIAL)]
        for ci, text in enumerate(header):
            set_single_cell(table.cell(0, ci), text, size=12)

        # Topic row.
        set_single_cell(table.cell(1, 0), "实习题目：" + TOPIC, size=12)

        # Two records per table.
        for rec_index in range(2):
            rec = RECORDS[ti * 2 + rec_index]
            time_row = 2 + rec_index * 2
            content_row = 3 + rec_index * 2
            set_single_cell(
                table.cell(time_row, 0),
                "时间：%s            %s" % (rec["date"], rec["weekday"]),
                size=12,
            )
            fill_record(table.cell(content_row, 0), rec)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print("generated:", OUT)


if __name__ == "__main__":
    main()
