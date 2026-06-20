"""全局配置：路径、数据库、风险阈值、老人模式参数。"""
from __future__ import annotations

import os
from dataclasses import dataclass

APP_NAME = "银盾反诈彩排室"
APP_VERSION = "1.0.0"
APP_SLOGAN = "演练一次，警惕一生"

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(_BASE_DIR, "data")
SCENARIO_DIR = os.path.join(DATA_DIR, "scenarios")
DB_PATH = os.path.join(DATA_DIR, "yindun.db")
REPORT_DIR = os.path.join(DATA_DIR, "reports")

for _d in (DATA_DIR, SCENARIO_DIR, REPORT_DIR):
    os.makedirs(_d, exist_ok=True)


@dataclass(frozen=True)
class RiskThreshold:
    """风险等级阈值配置。"""
    safe_max: int = 29
    low_max: int = 59
    medium_max: int = 89

    def level_of(self, value: int) -> int:
        if value <= self.safe_max:
            return 0
        if value <= self.low_max:
            return 1
        if value <= self.medium_max:
            return 2
        return 3


RISK_THRESHOLD = RiskThreshold()


@dataclass(frozen=True)
class ElderlyMode:
    """老人模式参数：大字体、高对比度、大按钮。"""
    enabled: bool = False
    base_font_size: int = 20
    bubble_font_size: int = 22
    option_min_height: int = 64
    primary_color: str = "#0B5ED7"
    danger_color: str = "#C1121F"
    bg_color: str = "#FFFFFF"
    text_color: str = "#000000"


DEFAULT_FONT_FAMILY = "Microsoft YaHei"


def app_style_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "theme.py")
