"""冷静机制：全屏遮罩 + 深呼吸倒计时。

为了对抗诈骗场景中的\"催促\"，系统在关键节点强制植入冷静机制。
当用户准备输入银行卡号、验证码等敏感信息时，自动弹出全屏遮罩，
显示深呼吸倒计时，模拟真实环境下的紧急阻断。
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QPainter, QColor
from PyQt6.QtWidgets import QDialog, QLabel, QVBoxLayout, QWidget

from app.core import theme
from app.core.config import ElderlyMode


_PHASES = [
    ("吸气", 4),
    ("屏息", 4),
    ("呼气", 6),
]


class CalmOverlay(QDialog):
    """全屏冷静遮罩对话框，完成深呼吸倒计时后发出 finished 信号。"""

    calm_completed = pyqtSignal()

    def __init__(self, parent: QWidget, elderly: ElderlyMode,
                 reason: str = "你正准备进行一项敏感操作") -> None:
        super().__init__(parent)
        self._elderly = elderly
        self.setWindowTitle("冷静一下")
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setWindowFlag(Qt.WindowType.Dialog)
        self.setModal(True)
        self._build(reason)

        self._phase_index = 0
        self._count = _PHASES[0][1]
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self._update_view()

    def _build(self, reason: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 48, 48, 48)
        layout.setSpacing(20)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        big = self._elderly.bubble_font_size + 8 if self._elderly.enabled else 18

        self._reason = QLabel(reason + "\n请先完成一次深呼吸")
        self._reason.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._reason.setWordWrap(True)
        self._reason.setFont(QFont(theme.DEFAULT_FONT_FAMILY, big, QFont.Weight.Bold))
        self._reason.setStyleSheet("color:#FFFFFF;")
        layout.addWidget(self._reason)

        self._phase = QLabel("吸气")
        self._phase.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._phase.setFont(QFont(theme.DEFAULT_FONT_FAMILY, big + 18, QFont.Weight.Bold))
        self._phase.setStyleSheet("color:#FFD54F;")
        layout.addWidget(self._phase)

        self._countdown = QLabel("4")
        self._countdown.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._countdown.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 96, QFont.Weight.Bold))
        self._countdown.setStyleSheet("color:#FFFFFF;")
        layout.addWidget(self._countdown)

        self._tip = QLabel("诈骗分子最擅长\"催促\"。此刻请放慢节奏，三思而后行。")
        self._tip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._tip.setWordWrap(True)
        self._tip.setFont(QFont(theme.DEFAULT_FONT_FAMILY, big))
        self._tip.setStyleSheet("color:#B3E5FC;")
        layout.addWidget(self._tip)

    def _update_view(self) -> None:
        name, secs = _PHASES[self._phase_index]
        self._phase.setText(name)
        self._countdown.setText(str(self._count))

    def _tick(self) -> None:
        self._count -= 1
        if self._count <= 0:
            self._phase_index += 1
            if self._phase_index >= len(_PHASES):
                self._timer.stop()
                self.calm_completed.emit()
                self.accept()
                return
            self._count = _PHASES[self._phase_index][1]
        self._update_view()

    def start(self) -> None:
        self.exec()

    def showEvent(self, event):  # type: ignore[override]
        super().showEvent(event)
        self._timer.start()

    def paintEvent(self, event):  # type: ignore[override]
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(20, 24, 33, 235))
