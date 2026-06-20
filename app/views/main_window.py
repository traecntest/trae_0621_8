"""主窗口：串联 MVC 各层，管理页面切换与演练全流程。"""
from __future__ import annotations

from typing import List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QFont, QIcon
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.core import theme
from app.core.config import APP_NAME, APP_SLOGAN, APP_VERSION, ElderlyMode
from app.controllers.script_engine import ScriptEngine
from app.models.database import Database, DrillRecord
from app.models.scenario import EndType, Node, Scenario
from app.services.report_generator import ReportGenerator
from app.views.chat_widget import ChatView
from app.views.calm_overlay import CalmOverlay


_DIFFICULTY_COLOR = {
    "high": ("高发高危", "#C1121F"),
    "medium": ("常见骗局", "#EF6C00"),
    "low": ("一般风险", "#2E7D32"),
}


class MainWindow(QMainWindow):
    """银盾反诈彩排室主窗口。"""

    def __init__(self, app) -> None:
        super().__init__()
        self._app = app
        self._db = Database()
        self._engine = ScriptEngine()
        self._engine.on_node_changed(self._on_node_changed)
        self._engine.on_ended(self._on_ended)
        self._report = ReportGenerator()

        self._elderly_enabled = False
        self._current_user_id: Optional[int] = None
        self._scenarios: List[Scenario] = self._engine.available_scenarios()
        self._current_scenario: Optional[Scenario] = None
        self._selected_scenario: Optional[Scenario] = None
        self._shown_nodes: List[Node] = []
        self._last_result: Optional[DrillRecord] = None

        self.setWindowTitle(f"{APP_NAME} 桌面系统 v{APP_VERSION}")
        self.resize(960, 680)
        self._build_menu()
        self._build_ui()
        self._refresh_users()

    # ---------- 老人模式 ----------
    def _elderly(self) -> ElderlyMode:
        return ElderlyMode(enabled=self._elderly_enabled)

    def _toggle_elderly(self) -> None:
        self._elderly_enabled = not self._elderly_enabled
        theme.apply_theme(self._app, self._elderly())
        self._rebuild_chat_view()
        self._elderly_action.setChecked(self._elderly_enabled)
        msg = "已开启老人模式：大字体、高对比度、大按钮。" if self._elderly_enabled \
            else "已关闭老人模式，恢复标准界面。"
        self.statusBar().showMessage(msg, 3000)

    # ---------- 菜单 ----------
    def _build_menu(self) -> None:
        menubar = self.menuBar()
        file_menu = menubar.addMenu("文件")

        history_action = QAction("演练记录", self)
        history_action.triggered.connect(self._show_history_page)
        file_menu.addAction(history_action)

        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        mode_menu = menubar.addMenu("模式")
        self._elderly_action = QAction("老人模式", self, checkable=True)
        self._elderly_action.triggered.connect(self._toggle_elderly)
        mode_menu.addAction(self._elderly_action)

        help_menu = menubar.addMenu("帮助")
        about_action = QAction("关于", self)
        about_action.triggered.connect(self._about)
        help_menu.addAction(about_action)

    # ---------- 页面构建 ----------
    def _build_ui(self) -> None:
        self._stack = QStackedWidget()
        self._home_page = self._build_home_page()
        self._drill_page = self._build_drill_page()
        self._result_page = self._build_result_page()
        self._history_page = self._build_history_page()
        self._stack.addWidget(self._home_page)
        self._stack.addWidget(self._drill_page)
        self._stack.addWidget(self._result_page)
        self._stack.addWidget(self._history_page)
        self.setCentralWidget(self._stack)
        self.statusBar().showMessage("就绪。请选择剧本开始反诈彩排。")

    def _card(self) -> QFrame:
        f = QFrame()
        f.setObjectName("card")
        return f

    def _build_home_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        title = QLabel(APP_NAME)
        title.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 30, QFont.Weight.Bold))
        title.setStyleSheet(f"color:{theme.PRIMARY};")
        layout.addWidget(title)

        slogan = QLabel(f"{APP_SLOGAN}  ——  在安全环境里彩排骗局，才能在真实来电前识破它。")
        slogan.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 13))
        slogan.setStyleSheet(f"color:{theme.TEXT_MUTED};")
        layout.addWidget(slogan)

        user_row = QHBoxLayout()
        user_row.addWidget(QLabel("演练人："))
        self._user_combo = QComboBox()
        self._user_combo.setMinimumWidth(200)
        user_row.addWidget(self._user_combo)
        btn_new_user = QPushButton("新建演练人")
        btn_new_user.clicked.connect(self._create_user)
        user_row.addWidget(btn_new_user)
        user_row.addStretch(1)
        layout.addLayout(user_row)

        sec = QLabel("选择剧本")
        sec.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 16, QFont.Weight.Bold))
        layout.addWidget(sec)

        grid_wrap = self._card()
        grid_layout = QGridLayout(grid_wrap)
        grid_layout.setContentsMargins(16, 16, 16, 16)
        grid_layout.setSpacing(12)
        self._scenario_cards: List[QPushButton] = []
        for i, sc in enumerate(self._scenarios):
            card = self._scenario_card(sc)
            grid_layout.addWidget(card, i // 2, i % 2)
            self._scenario_cards.append(card)
        layout.addWidget(grid_wrap)

        self._start_btn = QPushButton("开始演练")
        self._start_btn.setMinimumHeight(48)
        self._start_btn.clicked.connect(self._start_drill)
        layout.addWidget(self._start_btn)

        hint = QLabel("提示：演练过程中若出现红色高亮或深呼吸遮罩，说明已进入高风险环节，请谨慎选择。")
        hint.setStyleSheet(f"color:{theme.TEXT_MUTED};")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addStretch(1)
        return page

    def _scenario_card(self, sc: Scenario) -> QPushButton:
        label_text, color = _DIFFICULTY_COLOR.get(sc.difficulty, ("一般风险", "#2E7D32"))
        btn = QPushButton()
        btn.setProperty("role", "option")
        btn.setCheckable(True)
        btn.setAutoExclusive(True)
        btn.setMinimumHeight(110)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setText(f"{sc.title}\n{label_text} · {' / '.join(sc.tags[:3])}\n{sc.description[:38]}…")
        btn.clicked.connect(lambda _, s=sc, b=btn: self._select_scenario(s, b))
        btn.setStyleSheet(
            f"QPushButton[role='option']{{text-align:left;}}"
            f"QPushButton:checked{{border:3px solid {theme.PRIMARY}; background:#EEF4FF;}}"
        )
        return btn

    def _select_scenario(self, sc: Scenario, btn: QPushButton) -> None:
        self._selected_scenario = sc
        self.statusBar().showMessage(f"已选择：{sc.title}", 3000)

    def _build_drill_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setStyleSheet(f"background:{theme.PRIMARY};")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(16, 10, 16, 10)
        back = QPushButton("← 返回")
        back.clicked.connect(lambda: self._stack.setCurrentWidget(self._home_page))
        h_layout.addWidget(back)
        self._drill_title = QLabel("演练中")
        self._drill_title.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 15, QFont.Weight.Bold))
        self._drill_title.setStyleSheet("color:white;")
        h_layout.addWidget(self._drill_title)
        h_layout.addStretch(1)
        layout.addWidget(header)

        self._chat_container = QWidget()
        self._chat_layout = QVBoxLayout(self._chat_container)
        self._chat_layout.setContentsMargins(0, 0, 0, 0)
        self._chat_view = ChatView(self._elderly())
        self._chat_view.option_selected.connect(self._on_option_selected)
        self._chat_view.calm_requested.connect(self._on_calm_requested)
        self._chat_layout.addWidget(self._chat_view)
        layout.addWidget(self._chat_container, 1)
        return page

    def _rebuild_chat_view(self) -> None:
        old = self._chat_view
        self._chat_view = ChatView(self._elderly())
        self._chat_view.option_selected.connect(self._on_option_selected)
        self._chat_view.calm_requested.connect(self._on_calm_requested)
        self._chat_layout.replaceWidget(old, self._chat_view)
        old.deleteLater()
        if self._engine.is_started and self._shown_nodes:
            self._chat_view.rebuild(self._shown_nodes, self._engine.current_node,
                                    self._engine.current_risk)

    def _build_result_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        self._result_title = QLabel("演练结束")
        self._result_title.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 24, QFont.Weight.Bold))
        layout.addWidget(self._result_title)

        self._result_summary = QLabel("")
        self._result_summary.setWordWrap(True)
        self._result_summary.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 14))
        layout.addWidget(self._result_summary)

        self._result_flags = QLabel("")
        self._result_flags.setWordWrap(True)
        layout.addWidget(self._result_flags)

        row = QHBoxLayout()
        b_pdf = QPushButton("生成 PDF 行动卡")
        b_pdf.clicked.connect(self._generate_pdf)
        row.addWidget(b_pdf)
        b_img = QPushButton("生成分享图片")
        b_img.clicked.connect(self._generate_image)
        row.addWidget(b_img)
        b_again = QPushButton("重新演练")
        b_again.clicked.connect(self._start_drill)
        row.addWidget(b_again)
        b_home = QPushButton("返回首页")
        b_home.clicked.connect(lambda: self._stack.setCurrentWidget(self._home_page))
        row.addWidget(b_home)
        layout.addLayout(row)
        layout.addStretch(1)
        return page

    def _build_history_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        title = QLabel("演练记录")
        title.setFont(QFont(theme.DEFAULT_FONT_FAMILY, 20, QFont.Weight.Bold))
        layout.addWidget(title)

        self._stats_label = QLabel("")
        self._stats_label.setStyleSheet(f"color:{theme.TEXT_MUTED};")
        layout.addWidget(self._stats_label)

        self._history_list = QListWidget()
        layout.addWidget(self._history_list, 1)

        back = QPushButton("返回首页")
        back.clicked.connect(lambda: self._stack.setCurrentWidget(self._home_page))
        layout.addWidget(back)
        return page

    # ---------- 用户 ----------
    def _refresh_users(self) -> None:
        self._user_combo.clear()
        users = self._db.list_users()
        for u in users:
            self._user_combo.addItem(f"{u.name}（{u.age_group}）", u.id)
        if users:
            self._current_user_id = users[0].id
            self._user_combo.setCurrentIndex(0)
        else:
            self._current_user_id = None

    def _create_user(self) -> None:
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "新建演练人", "请输入姓名/称呼：")
        if not ok or not name.strip():
            return
        age_group = "elder" if self._elderly_enabled else "adult"
        uid = self._db.add_user(name.strip(), age_group)
        self._refresh_users()
        for i in range(self._user_combo.count()):
            if self._user_combo.itemData(i) == uid:
                self._user_combo.setCurrentIndex(i)
                break
        self.statusBar().showMessage(f"已创建演练人：{name.strip()}", 3000)

    def _ensure_user(self) -> int:
        uid = self._user_combo.currentData()
        if uid is None:
            uid = self._db.add_user("默认演练人", "elder" if self._elderly_enabled else "adult")
            self._refresh_users()
        self._current_user_id = uid
        return uid

    # ---------- 演练流程 ----------
    def _start_drill(self) -> None:
        sc = self._selected_scenario
        if sc is None and self._scenarios:
            sc = self._scenarios[0]
        if sc is None:
            QMessageBox.information(self, "提示", "未找到可用剧本。")
            return
        self._ensure_user()
        self._current_scenario = sc
        self._shown_nodes.clear()
        self._drill_title.setText(f"{sc.title}（{sc.difficulty}）")
        self._stack.setCurrentWidget(self._drill_page)
        self._chat_view.clear_messages()
        self._chat_view.clear_options()
        self._engine.start(sc)
        self.statusBar().showMessage(f"演练开始：{sc.title}")

    def _on_node_changed(self, node: Node, assessment) -> None:
        self._shown_nodes.append(node)
        self._chat_view.set_node(node, assessment)

    def _on_option_selected(self, idx: int) -> None:
        self._engine.select_option(idx)

    def _on_calm_requested(self) -> None:
        reason = "你正准备进行一项敏感操作（如输入银行卡号 / 验证码）"
        overlay = CalmOverlay(self, self._elderly(), reason)
        overlay.calm_completed.connect(self._chat_view.resume_after_calm)
        overlay.exec()

    def _on_ended(self, result) -> None:
        record = self._db.save_drill(self._to_record(result))
        self._last_result = result
        self._show_result(result)
        self._stack.setCurrentWidget(self._result_page)
        self.statusBar().showMessage(
            f"演练结束：{result.level_name}，已保存记录 #{record}")

    def _to_record(self, result) -> "DrillRecord":
        from app.models.database import DrillRecord
        return DrillRecord(
            id=None,
            user_id=self._current_user_id or 0,
            scenario_id=result.scenario_id,
            scenario_title=result.scenario_title,
            final_risk=result.final_risk,
            level_name=result.level_name,
            end_type=result.end_type.value,
            passed=result.passed,
            steps=result.steps,
        )

    def _show_result(self, result) -> None:
        sc = self._current_scenario
        if result.passed:
            head = f"✅ 恭喜，你成功识破了「{result.scenario_title}」骗局！"
            color = theme.SUCCESS
        else:
            head = f"⚠️ 很遗憾，在「{result.scenario_title}」演练中你\"中招\"了。"
            color = theme.DANGER
        self._result_title.setText(head)
        self._result_title.setStyleSheet(f"color:{color};")
        self._result_summary.setText(
            f"最终风险值：{result.final_risk}/100（{result.level_name}）\n"
            f"结局类型：{self._end_label(result.end_type)}\n"
            f"演练步数：{len(result.steps)}")
        flags = "【该骗局的核心识别要点】\n" + "\n".join(
            f"• {f}" for f in (sc.red_flags if sc else []))
        self._result_flags.setText(flags)

    @staticmethod
    def _end_label(end_type) -> str:
        return {
            EndType.SAFE: "成功识破（安全）",
            EndType.CAUGHT: "不幸中招（受骗）",
            EndType.PARTIAL: "部分识破（有惊无险）",
            EndType.NONE: "未知",
        }.get(end_type, "未知")

    # ---------- 报告 ----------
    def _generate_pdf(self) -> None:
        if not self._last_result or not self._current_scenario:
            return
        try:
            path = self._report.generate_pdf(
                self._last_result, self._current_scenario,
                self._current_user_name())
        except Exception as e:
            QMessageBox.critical(self, "生成失败", f"PDF 生成出错：{e}")
            return
        QMessageBox.information(self, "已生成 PDF",
                                f"家庭防骗行动卡已保存：\n{path}\n\n可打印后交给家中老人。")

    def _generate_image(self) -> None:
        if not self._last_result or not self._current_scenario:
            return
        try:
            path = self._report.generate_image(
                self._last_result, self._current_scenario,
                self._current_user_name())
        except Exception as e:
            QMessageBox.critical(self, "生成失败", f"图片生成出错：{e}")
            return
        QMessageBox.information(self, "已生成图片",
                                f"分享图片已保存：\n{path}\n\n可发送给家人。")

    def _current_user_name(self) -> str:
        text = self._user_combo.currentText()
        return text.split("（")[0] if text else "家庭成员"

    # ---------- 关于 ----------
    def _about(self) -> None:
        QMessageBox.about(
            self, f"关于 {APP_NAME}",
            f"<h3>{APP_NAME} 桌面系统</h3>"
            f"<p>版本 {APP_VERSION}</p>"
            f"<p>在安全的桌面环境里彩排各类诈骗场景，"
            f"通过剧本演练与风险评估，帮助中老年人建立反诈肌肉记忆。</p>"
            f"<p>技术栈：Python · PyQt6 · SQLite · ReportLab</p>")

    # ---------- 历史 ----------
    def _show_history_page(self) -> None:
        self._history_list.clear()
        records = self._db.list_drills(limit=100)
        stats = self._db.stats()
        self._stats_label.setText(
            f"累计演练 {stats['total']} 次，成功识破 {stats['passed']} 次，"
            f"中招 {stats['failed']} 次。")
        for r in records:
            mark = "✅" if r.passed else "⚠️"
            item_text = (f"{mark} {r.created_at}  {r.scenario_title}  "
                         f"风险 {r.final_risk}/100（{r.level_name}）")
            item = QListWidgetItem(item_text)
            self._history_list.addItem(item)
        self._stack.setCurrentWidget(self._history_page)
