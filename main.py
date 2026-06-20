"""银盾反诈彩排室桌面系统 - 启动入口。

启动流程：创建 QApplication -> 应用主题 -> 构建主窗口 -> 进入事件循环。
"""
from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from app.core.config import APP_NAME, ElderlyMode
from app.core.theme import apply_theme
from app.views.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("YinDun")

    apply_theme(app, ElderlyMode(enabled=False))

    window = MainWindow(app)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
