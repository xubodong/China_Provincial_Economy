"""Render a compact PDF report with ReportLab."""

from __future__ import annotations

import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
PDF_PATH = Path(os.environ.get("REPORT_PDF_PATH", ROOT / "Report.pdf"))


def register_font() -> str:
    candidates = [
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\simsun.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
    ]
    for font_path in candidates:
        if font_path.exists():
            pdfmetrics.registerFont(TTFont("CNFont", str(font_path)))
            return "CNFont"
    return "Helvetica"


def paragraph(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text.replace("\n", "<br/>"), style)


def add_image(story: list, filename: str, caption: str, font_name: str) -> None:
    path = OUTPUT / filename
    if not path.exists():
        return
    story.append(Spacer(1, 0.25 * cm))
    img = Image(str(path))
    max_width = 16.5 * cm
    max_height = 10.5 * cm
    ratio = min(max_width / img.imageWidth, max_height / img.imageHeight)
    img.drawWidth = img.imageWidth * ratio
    img.drawHeight = img.imageHeight * ratio
    story.append(img)
    story.append(Paragraph(caption, ParagraphStyle("caption", fontName=font_name, fontSize=9, alignment=TA_CENTER)))
    story.append(Spacer(1, 0.35 * cm))


def main() -> None:
    font_name = register_font()
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "title",
        parent=styles["Title"],
        fontName=font_name,
        fontSize=20,
        leading=26,
        alignment=TA_CENTER,
        spaceAfter=14,
    )
    h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontName=font_name, fontSize=14, leading=18, spaceBefore=10)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontName=font_name, fontSize=10.5, leading=16, firstLineIndent=18)
    normal = ParagraphStyle("normal", parent=styles["BodyText"], fontName=font_name, fontSize=10.5, leading=16)

    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.7 * cm,
        bottomMargin=1.6 * cm,
    )

    story = [
        Paragraph("中国省级经济面板数据整理与可视化", title),
        paragraph("作业类型：小组作业<br/>小组：第一组（G01）<br/>选题：中国省级经济面板数据整理与可视化<br/>小组成员：龙昊文（25210204）、潘福璋（25210218）、沈婷婷（25210230）、张璇（25210303）、许博东（25210269）、张梦洁（25210299）、吴小飞（25210261）、高一婷（25210134）<br/>作业编号：ex_Team01<br/>版本号：v1<br/>课程：数据分析与经济决策<br/>GitHub 仓库：https://github.com/xubodong/ds2026-G1-China_Provincial_Economy<br/>GitHub Pages：https://xubodong.github.io/ds2026-G1-China_Provincial_Economy/china_provincial_economy_dashboard.html<br/>日期：2026-05-15", normal),
        Spacer(1, 0.5 * cm),
        Paragraph("摘要", h1),
        paragraph("本文基于国家统计局国家数据平台数据，构建中国 31 个省级行政区经济数据集，并通过图表展示区域经济规模、产业结构、居民收入和 GDP 排名变化。结果显示，广东、江苏、山东、浙江继续处于全国 GDP 第一梯队；东部地区 GDP 占比约 52.4%；人均 GDP 与居民收入高度相关。", body),
        Paragraph("数据来源与清洗", h1),
        paragraph("本项目数据来源统一写为：国家统计局国家数据平台： https://data.stats.gov.cn。GDP 面板保留 2011-2024 年，2025 年横截面指标整理为 31 省主要经济社会指标。清洗过程统一省份名称、年份范围和指标单位，并计算人均 GDP、三次产业占比和 GDP 同比名义增速。", body),
    ]

    quality = [
        ["数据集", "范围", "省份数", "记录数/字段数", "主要说明"],
        ["GDP 面板", "2011-2024", "31", "434 条", "GDP 无缺失"],
        ["2025 横截面", "2025", "31", "24 字段", "少量未披露指标保留为空值"],
    ]
    table = Table(quality, colWidths=[3 * cm, 3 * cm, 2 * cm, 3 * cm, 5.2 * cm])
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F5597")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CCCCCC")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
            ]
        )
    )
    story.append(table)
    story.append(PageBreak())

    story.append(Paragraph("可视化结果", h1))
    add_image(story, "fig01_2025_gdp_top15.png", "图 1  2025 年省级 GDP 前 15 位", font_name)
    add_image(story, "fig02_2025_region_gdp_share.png", "图 2  2025 年四大区域 GDP 占比", font_name)
    add_image(story, "fig03_2025_sector_structure.png", "图 3  2025 年各省产业结构", font_name)
    story.append(PageBreak())
    add_image(story, "fig04_2025_gdp_income_scatter.png", "图 4  2025 年人均 GDP 与居民收入关系", font_name)
    add_image(story, "fig05_2011_2024_gdp_trends_top8.png", "图 5  2011-2024 年 GDP 规模前 8 省份趋势", font_name)
    add_image(story, "fig06_gdp_rank_change.png", "图 6  主要省份 GDP 排名变化", font_name)
    add_image(story, "fig07_gdp_growth_heatmap.png", "图 7  2012-2024 年主要省份 GDP 名义增速热力图", font_name)

    story.append(Paragraph("主要发现", h1))
    findings = [
        "第一，经济总量高度集中，广东、江苏、山东、浙江构成全国经济第一梯队。",
        "第二，区域差异仍然明显，东部地区 GDP 占比最高，中部和西部规模接近。",
        "第三，产业结构与发展阶段相关，高收入省份通常第三产业占比更高。",
        "第四，人均 GDP 与居民收入高度同步，相关系数约为 0.96。",
        "第五，西藏、甘肃、河北、河南、安徽等省份 2025 年增速相对较高，体现追赶型增长特征。",
    ]
    for item in findings:
        story.append(paragraph(item, body))

    story.append(Paragraph("政策建议", h1))
    advice = [
        "东部地区应继续推动数字经济、先进制造业和现代服务业融合。",
        "中西部地区应加强产业承接、交通基础设施和数字基础设施建设。",
        "东北地区应推进产业更新、人口吸引和营商环境改善。",
        "居民收入偏低地区应把扩大就业和提升劳动生产率作为重点。",
    ]
    for item in advice:
        story.append(paragraph(item, body))

    story.append(Paragraph("参考资料", h1))
    refs = [
        "国家统计局国家数据平台： https://data.stats.gov.cn",
    ]
    for ref in refs:
        story.append(paragraph(ref, normal))

    doc.build(story)
    print(PDF_PATH)


if __name__ == "__main__":
    main()
