"""聊天式界面视图：动态渲染聊天气泡、选项按钮与风险提示。

界面层根据后端返回的数据动态渲染，并高亮显示风险提示区域。
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QProgressBar,
    QSizePolicy,
)

from app.core import theme
from app.core.config import ElderlyMode
from app.controllers.risk_assessor import RiskAssessment, RiskLevel
from app.models.scenario import Node, Speaker


class ChatBubble(QFrame):
    """单个聊天气泡。根据发言者类型使用不同样式，风险节点高亮。"""

    def __init__(self, node: Node, elderly: ElderlyMode) -> None:
        super().__init__()
        self.setObjectName("ChatBubble")
        self._elderly = elderly
        self._node = node
        self._build()

    def _build(self) -> None:
        speaker = self._node.speaker
        fs = self._elderly.bubble_font_size if self._elderly.enabled else 14

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(6)

        name_label = QLabel(self._node.name or self._speaker_label())
        name_label.setFont(QFont(theme.DEFAULT_FONT_FAMILY, fs - 2, QFont.Weight.Bold))
        layout.addWidget(name_label)

        text_label = QLabel(self._node.text)
        text_label.setWordWrap(True)
        text_label.setFont(QFont(theme.DEFAULT_FONT_FAMILY, fs))
        text_label.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(text_label)

        self._apply_style(speaker)

    def _speaker_label(self) -> str:
        return {
            Speaker.SCAMMER: "对方",
            Speaker.USER: "我",
            Speaker.SYSTEM: "系统提示",
        }.get(self._node.speaker, "消息")

    def _apply_style(self, speaker: Speaker) -> None:
        danger = self._node.calm or (self._node.end_type.value == "caught")
        if self._elderly.enabled:
            bg = "#FFFFFF"
            border = self._elderly.danger_color if danger else "#000000"
            self.setStyleSheet(
                f"#ChatBubble {{ background:{bg}; border:3px solid {border};"
                f" border-radius:14px; }}"
            )
            return

        if speaker == Speaker.SCAMMER:
            bg, border = theme.BUBBLE_SCAMMER, theme.BUBBLE_SCAMMER_BORDER
        elif speaker == Speaker.SYSTEM:
            bg, border = theme.BUBBLE_SYSTEM, theme.BUBBLE_SYSTEM_BORDER
        else:
            bg, border = theme.BUBBLE_USER, theme.PRIMARY
        if danger:
            border = theme.DANGER
            bg = "#FFF3F3"
        self.setStyleSheet(
            f"#ChatBubble {{ background:{bg}; border:2px solid {border};"
            f" border-radius:12px; }}"
        )


class RiskMeter(QFrame):
    """风险等级仪表：进度条 + 等级标签 + 建议。"""

    def __init__(self, elderly: ElderlyMode) -> None:
        super().__init__()
        self._elderly = elderly
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(6)

        self._title = QLabel("实时风险")
        self._title.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 12, QFont.Weight.Bold))
        layout.addWidget(self._title)

        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(16)
        layout.addWidget(self._bar)

        self._level = QLabel("安全")
        self._level.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 14, QFont.Weight.Bold))
        layout.addWidget(self._level)

        self._advice = QLabel("当前判断稳健，继续保持警惕。")
        self._advice.setWordWrap(True)
        layout.addWidget(self._advice)
        self.update_assessment(
            RiskAssessment(0, RiskLevel.SAFE, "安全", theme.SUCCESS, "", 0))

    def update_assessment(self, a: RiskAssessment) -> None:
        self._bar.setValue(a.progress)
        self._bar.setStyleSheet(
            f"QProgressBar::chunk {{ background-color:{a.color}; border-radius:6px; }}"
        )
        self._level.setText(f"风险等级：{a.name}（{a.value}/100）")
        self._level.setStyleSheet(f"color:{a.color}; font-weight:bold;")
        self._advice.setText(a.advice)


class ChatView(QWidget):
    """聊天主视图：滚动气泡区 + 风险仪表 + 选项区。"""

    option_selected = pyqtSignal(int)
    calm_requested = pyqtSignal()

    def __init__(self, elderly: ElderlyMode) -> None:
        super().__init__()
        self._elderly = elderly
        self._calm_pending = False
        self._pending_node: Node | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._messages_widget = QWidget()
        self._messages_layout = QVBoxLayout(self._messages_widget)
        self._messages_layout.setContentsMargins(16, 16, 16, 16)
        self._messages_layout.setSpacing(12)
        self._messages_layout.addStretch(1)
        self._scroll.setWidget(self._messages_widget)
        layout.addWidget(self._scroll, 1)

        self._risk_meter = RiskMeter(elderly)
        layout.addWidget(self._risk_meter)

        self._options_widget = QWidget()
        self._options_layout = QVBoxLayout(self._options_widget)
        self._options_layout.setContentsMargins(16, 0, 16, 10)
        self._options_layout.setSpacing(8)
        layout.addWidget(self._options_widget)

    def clear_messages(self) -> None:
        while self._messages_layout.count() > 1:
            item = self._messages_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def add_bubble(self, node: Node) -> None:
        bubble = ChatBubble(node, self._elderly)
        align = (Qt.AlignmentFlag.AlignRight if node.speaker == Speaker.USER
                 else Qt.AlignmentFlag.AlignLeft)
        bubble.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self._messages_layout.insertWidget(
            self._messages_layout.count() - 1, bubble, alignment=align)
        self._scroll_to_bottom()

    def _scroll_to_bottom(self) -> None:
        from PyQt6.QtCore import QTimer
        sb = self._scroll.verticalScrollBar()
        QTimer.singleShot(30, lambda: sb.setValue(sb.maximum()))

    def update_risk(self, assessment: RiskAssessment) -> None:
        self._risk_meter.update_assessment(assessment)

    def clear_options(self) -> None:
        while self._options_layout.count():
            item = self._options_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _render_options(self, node: Node) -> None:
        self._calm_pending = False
        for i, opt in enumerate(node.options):
            btn = QPushButton(opt.text)
            btn.setProperty("role", "option")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            min_h = self._elderly.option_min_height if self._elderly.enabled else 44
            btn.setMinimumHeight(min_h)
            btn.clicked.connect(lambda _, idx=i: self.option_selected.emit(idx))
            self._options_layout.addWidget(btn)

    def rebuild(self, nodes, current: Node, assessment: RiskAssessment) -> None:
        """重建聊天（用于切换老人模式后重绘），不重新触发冷静机制。"""
        self.clear_messages()
        self.clear_options()
        for n in nodes:
            self.add_bubble(n)
        self.update_risk(assessment)
        self._pending_node = current
        if current.is_end:
            return
        self._render_options(current)

    def set_node(self, node: Node, assessment: RiskAssessment) -> None:
        """渲染一个新节点：气泡 + 选项，并处理冷静机制。"""
        self._pending_node = node
        self.add_bubble(node)
        self.update_risk(assessment)
        self.clear_options()
        self._calm_pending = node.calm

        if node.is_end:
            return
        if node.calm:
            self.calm_requested.emit()
            return
        self._render_options(node)

    def resume_after_calm(self) -> None:
        """冷静倒计时结束后，继续渲染当前节点的选项。"""
        if self._calm_pending and self._pending_node is not None:
            self._render_options(self._pending_node)
