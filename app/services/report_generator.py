"""家庭防骗行动卡生成：ReportLab 生成 PDF，PyQt6 生成可分享的图片。

演练结束后生成\"家庭防骗行动卡\"PDF，预留打印接口；
并支持一键生成包含关键要点的图片，方便通过社交软件发送给家人。
"""
from __future__ import annotations

import os
from datetime import datetime
from typing import List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from app.core.config import APP_NAME, REPORT_DIR
from app.models.scenario import DrillResult, Scenario

try:
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    _CJK_FONT = "STSong-Light"
except Exception:  # pragma: no cover - 退化兜底
    _CJK_FONT = "Helvetica"


_CHECKLIST = [
    "凡是要求转账到\"安全账户\"的，一律是诈骗，立即挂断。",
    "凡是索要短信验证码、支付密码的，一律拒绝。",
    "凡是要求下载会议软件开启\"屏幕共享\"的，一律终止。",
    "遇到\"亲友出事急用钱\"，先打电话给本人当面核实，再决定。",
    "不轻信来电显示，公检法办案必走正规法律程序。",
    "存好反诈专线 96110 与报警电话 110，遇到可疑情况随时拨打。",
]


class ReportGenerator:
    """生成 PDF 与图片形式的家庭防骗行动卡。"""

    def __init__(self, output_dir: str = REPORT_DIR) -> None:
        self._output_dir = output_dir
        os.makedirs(self._output_dir, exist_ok=True)

    # ---------- PDF ----------
    def generate_pdf(self, result: DrillResult, scenario: Scenario,
                     user_name: str = "家庭成员") -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(self._output_dir,
                            f"yindun_card_{result.scenario_id}_{timestamp}.pdf")
        doc = SimpleDocTemplate(
            path, pagesize=A4,
            leftMargin=20 * mm, rightMargin=20 * mm,
            topMargin=18 * mm, bottomMargin=18 * mm,
            title="家庭防骗行动卡",
        )
        styles = getSampleStyleSheet()
        h1 = ParagraphStyle("h1", parent=styles["Title"], fontName=_CJK_FONT,
                            fontSize=22, leading=28, textColor=colors.HexColor("#0B5ED7"))
        h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName=_CJK_FONT,
                            fontSize=14, leading=20, textColor=colors.HexColor("#C1121F"))
        body = ParagraphStyle("body", parent=styles["Normal"], fontName=_CJK_FONT,
                              fontSize=11, leading=18)
        small = ParagraphStyle("small", parent=body, fontSize=9,
                               textColor=colors.HexColor("#6A737D"))

        story = []
        story.append(Paragraph(f"{APP_NAME} · 家庭防骗行动卡", h1))
        story.append(Paragraph("演练一次，警惕一生。请将本卡转给家中老人与亲友。", small))
        story.append(Spacer(1, 8 * mm))

        result_label = "成功识破" if result.passed else "不幸中招"
        summary = [
            ["演练人", user_name],
            ["演练剧本", result.scenario_title],
            ["最终风险", f"{result.final_risk}/100（{result.level_name}）"],
            ["演练结果", result_label],
            ["生成时间", datetime.now().strftime("%Y-%m-%d %H:%M")],
        ]
        tbl = Table(summary, colWidths=[35 * mm, 120 * mm])
        tbl.setStyle(TableStyle([
            ("FONT", (0, 0), (-1, -1), _CJK_FONT, 11),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF4FF")),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0B5ED7")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E1E4E8")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 6 * mm))

        story.append(Paragraph("该骗局的危险信号", h2))
        for flag in scenario.red_flags:
            story.append(Paragraph(f"• {flag}", body))
        story.append(Spacer(1, 4 * mm))

        story.append(Paragraph("家庭防骗行动清单", h2))
        for i, item in enumerate(_CHECKLIST, 1):
            story.append(Paragraph(f"{i}. {item}", body))
        story.append(Spacer(1, 6 * mm))

        story.append(Paragraph("紧急联系方式", h2))
        story.append(Paragraph("• 反诈专线：96110　　报警电话：110", body))
        story.append(Paragraph("• 全国反诈中心 APP 举报可疑电话与短信。", body))
        story.append(Spacer(1, 6 * mm))
        story.append(Paragraph("—— 本卡由银盾反诈彩排室自动生成，请勿用于商业用途。", small))

        doc.build(story)
        return path

    # ---------- 图片 ----------
    def generate_image(self, result: DrillResult, scenario: Scenario,
                       user_name: str = "家庭成员") -> str:
        from PyQt6.QtCore import QRectF, Qt
        from PyQt6.QtGui import (QPixmap, QPainter, QColor, QFont,
                                   QPainterPath, QPen)

        w, h = 1080, 1350
        pixmap = QPixmap(w, h)
        pixmap.fill(QColor("#F5F7FA"))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        fam = "Microsoft YaHei"

        def draw_rounded(x, y, ww, hh, color):
            path = QPainterPath()
            path.addRoundedRect(QRectF(x, y, ww, hh), 24, 24)
            painter.fillPath(path, color)

        # 顶部条
        draw_rounded(40, 40, w - 80, 150, QColor("#0B5ED7"))
        painter.setPen(QColor("#FFFFFF"))
        painter.setFont(QFont(fam, 40, QFont.Weight.Bold))
        painter.drawText(QRectF(70, 60, w - 140, 60), Qt.AlignmentFlag.AlignLeft,
                         f"{APP_NAME}")
        painter.setFont(QFont(fam, 20))
        painter.drawText(QRectF(72, 120, w - 140, 50), Qt.AlignmentFlag.AlignLeft,
                         "家庭防骗行动卡 · 演练一次，警惕一生")

        # 摘要卡
        draw_rounded(40, 220, w - 80, 230, QColor("#FFFFFF"))
        painter.setPen(QColor("#1F2328"))
        painter.setFont(QFont(fam, 22, QFont.Weight.Bold))
        painter.drawText(QRectF(70, 240, w - 140, 40), Qt.AlignmentFlag.AlignLeft,
                         f"演练剧本：{result.scenario_title}")
        result_label = "成功识破" if result.passed else "不幸中招"
        result_color = QColor("#2E7D32") if result.passed else QColor("#C1121F")
        painter.setFont(QFont(fam, 20))
        painter.drawText(QRectF(70, 290, w - 140, 40), Qt.AlignmentFlag.AlignLeft,
                         f"演练人：{user_name}")
        painter.drawText(QRectF(70, 335, w - 140, 40), Qt.AlignmentFlag.AlignLeft,
                         f"最终风险：{result.final_risk}/100（{result.level_name}）")
        painter.setPen(result_color)
        painter.setFont(QFont(fam, 28, QFont.Weight.Bold))
        painter.drawText(QRectF(70, 385, w - 140, 50), Qt.AlignmentFlag.AlignLeft,
                         f"演练结果：{result_label}")

        # 危险信号
        draw_rounded(40, 470, w - 80, 250, QColor("#FFF3F3"))
        painter.setPen(QColor("#C1121F"))
        painter.setFont(QFont(fam, 24, QFont.Weight.Bold))
        painter.drawText(QRectF(70, 490, w - 140, 40), Qt.AlignmentFlag.AlignLeft,
                         "该骗局的危险信号")
        painter.setPen(QColor("#1F2328"))
        painter.setFont(QFont(fam, 18))
        y = 540
        for flag in scenario.red_flags[:4]:
            painter.drawText(QRectF(70, y, w - 140, 80),
                             Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap,
                             f"• {flag}")
            y += 45

        # 行动清单
        draw_rounded(40, 740, w - 80, 360, QColor("#FFFFFF"))
        painter.setPen(QColor("#0B5ED7"))
        painter.setFont(QFont(fam, 24, QFont.Weight.Bold))
        painter.drawText(QRectF(70, 760, w - 140, 40), Qt.AlignmentFlag.AlignLeft,
                         "家庭防骗行动清单")
        painter.setPen(QColor("#1F2328"))
        painter.setFont(QFont(fam, 18))
        y = 810
        for i, item in enumerate(_CHECKLIST[:6], 1):
            painter.drawText(QRectF(70, y, w - 140, 60),
                             Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap,
                             f"{i}. {item}")
            y += 48

        # 紧急联系
        draw_rounded(40, 1120, w - 80, 190, QColor("#0B5ED7"))
        painter.setPen(QColor("#FFFFFF"))
        painter.setFont(QFont(fam, 24, QFont.Weight.Bold))
        painter.drawText(QRectF(70, 1140, w - 140, 40), Qt.AlignmentFlag.AlignLeft,
                         "紧急联系：反诈 96110 · 报警 110")
        painter.setFont(QFont(fam, 18))
        painter.drawText(QRectF(72, 1190, w - 140, 40), Qt.AlignmentFlag.AlignLeft,
                         "转发本卡给家中老人，关键时刻能保住养老钱。")
        painter.setFont(QFont(fam, 14))
        painter.drawText(QRectF(72, 1255, w - 140, 40), Qt.AlignmentFlag.AlignLeft,
                         "—— 银盾反诈彩排室 自动生成")

        painter.end()

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(self._output_dir,
                            f"yindun_card_{result.scenario_id}_{timestamp}.png")
        pixmap.save(path, "PNG")
        return path

    @property
    def emergency_contacts(self) -> List[str]:
        return ["反诈专线 96110", "报警电话 110"]
