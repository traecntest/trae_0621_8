"""主题与样式表：普通模式与老人模式。"""
from __future__ import annotations

from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication

from app.core.config import DEFAULT_FONT_FAMILY, ElderlyMode


PRIMARY = "#1F6FEB"
PRIMARY_HOVER = "#155AB8"
DANGER = "#D32F2F"
WARNING = "#F9A825"
SUCCESS = "#2E7D32"
BG = "#F5F7FA"
CARD = "#FFFFFF"
BORDER = "#E1E4E8"
TEXT = "#1F2328"
TEXT_MUTED = "#6A737D"

BUBBLE_SCAMMER = "#FFFFFF"
BUBBLE_SCAMMER_BORDER = "#E1E4E8"
BUBBLE_USER = "#1F6FEB"
BUBBLE_USER_TEXT = "#FFFFFF"
BUBBLE_SYSTEM = "#FFF8E1"
BUBBLE_SYSTEM_BORDER = "#FFE082"


def _base_qss(font_size: int) -> str:
    return f"""
    QWidget {{
        font-family: "{DEFAULT_FONT_FAMILY}";
        color: {TEXT};
    }}
    QMainWindow, QDialog {{
        background-color: {BG};
    }}
    QLabel {{
        color: {TEXT};
    }}
    QPushButton {{
        background-color: {PRIMARY};
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 18px;
        font-size: {font_size}px;
    }}
    QPushButton:hover {{
        background-color: {PRIMARY_HOVER};
    }}
    QPushButton:disabled {{
        background-color: #B0BEC5;
    }}
    QPushButton[role="option"] {{
        background-color: {CARD};
        color: {TEXT};
        border: 1px solid {BORDER};
        text-align: left;
        padding: 12px 16px;
    }}
    QPushButton[role="option"]:hover {{
        border: 2px solid {PRIMARY};
        background-color: #EEF4FF;
    }}
    QPushButton[role="danger"] {{
        background-color: {DANGER};
    }}
    QPushButton[role="danger"]:hover {{
        background-color: #B71C1C;
    }}
    QFrame#card {{
        background-color: {CARD};
        border: 1px solid {BORDER};
        border-radius: 12px;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: #C4C9D4;
        border-radius: 5px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: #A0A6B2;
    }}
    QScrollBar::add-line, QScrollBar::sub-line {{
        height: 0;
    }}
    """


def _elderly_qss(em: ElderlyMode) -> str:
    fs = em.bubble_font_size
    return f"""
    QWidget {{
        font-family: "{DEFAULT_FONT_FAMILY}";
        color: {em.text_color};
        font-size: {em.base_font_size}px;
    }}
    QMainWindow, QDialog {{
        background-color: {em.bg_color};
    }}
    QPushButton {{
        background-color: {em.primary_color};
        color: white;
        border: 3px solid #073B9C;
        border-radius: 12px;
        padding: 16px 24px;
        font-size: {fs}px;
        font-weight: bold;
        min-height: {em.option_min_height}px;
    }}
    QPushButton:hover {{
        background-color: #0A4FB0;
    }}
    QPushButton[role="option"] {{
        background-color: #FFF3CD;
        color: {em.text_color};
        border: 3px solid {em.danger_color};
        text-align: left;
        padding: 16px 20px;
        min-height: {em.option_min_height}px;
    }}
    QPushButton[role="option"]:hover {{
        background-color: #FFE69C;
        border: 4px solid {em.danger_color};
    }}
    QPushButton[role="danger"] {{
        background-color: {em.danger_color};
        border: 3px solid #7A0E15;
    }}
    QFrame#card {{
        background-color: {em.bg_color};
        border: 3px solid {em.danger_color};
        border-radius: 14px;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 18px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {em.danger_color};
        border-radius: 9px;
        min-height: 40px;
    }}
    QScrollBar::add-line, QScrollBar::sub-line {{
        height: 0;
    }}
    """


def apply_theme(app: QApplication, elderly: ElderlyMode) -> None:
    """根据模式应用全局样式表与调色板。"""
    if elderly.enabled:
        qss = _elderly_qss(elderly)
    else:
        qss = _base_qss(14)
    app.setStyleSheet(qss)

    palette = app.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor(BG if not elderly.enabled else elderly.bg_color))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(TEXT if not elderly.enabled else elderly.text_color))
    app.setPalette(palette)
