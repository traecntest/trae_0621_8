"""风险评估模块：实时计算用户行为的累计风险等级。

当用户在剧本中点击某个选项时，后端读取该选项的风险权重，
由本模块计算累计风险等级，界面据此高亮风险提示区域。
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import List

from app.core.config import RISK_THRESHOLD


class RiskLevel(IntEnum):
    """风险等级。"""
    SAFE = 0      # 安全
    LOW = 1       # 低危
    MEDIUM = 2     # 中危
    HIGH = 3       # 高危（已中招边缘）


@dataclass(frozen=True)
class RiskAssessment:
    """一次风险评估的结果。"""
    value: int
    level: RiskLevel
    name: str
    color: str
    advice: str
    progress: int

    @property
    def is_dangerous(self) -> bool:
        return self.level >= RiskLevel.MEDIUM


_LEVEL_META = {
    RiskLevel.SAFE: {
        "name": "安全",
        "color": "#2E7D32",
        "advice": "当前判断稳健，继续保持警惕。",
    },
    RiskLevel.LOW: {
        "name": "低危",
        "color": "#F9A825",
        "advice": "已出现轻微风险信号，请三思而后行。",
    },
    RiskLevel.MEDIUM: {
        "name": "中危",
        "color": "#EF6C00",
        "advice": "风险较高！对方可能在套取信息，立即中止交流。",
    },
    RiskLevel.HIGH: {
        "name": "高危",
        "color": "#C1121F",
        "advice": "极高风险！这是典型诈骗手法，请立即挂断并报警。",
    },
}


class RiskAssessor:
    """风险评估器：维护累计风险值并输出等级与建议。"""

    MAX_RISK = 100

    def __init__(self) -> None:
        self._value: int = 0
        self._history: List[int] = []

    @property
    def value(self) -> int:
        return self._value

    @property
    def history(self) -> List[int]:
        return list(self._history)

    def reset(self) -> None:
        self._value = 0
        self._history.clear()

    def add(self, delta: int) -> RiskAssessment:
        """累加一次选项风险并返回最新评估。"""
        self._value = max(0, min(self.MAX_RISK, self._value + max(0, delta)))
        self._history.append(self._value)
        return self.assess()

    def assess(self) -> RiskAssessment:
        level = RiskLevel(RISK_THRESHOLD.level_of(self._value))
        meta = _LEVEL_META[level]
        progress = min(100, int(self._value / self.MAX_RISK * 100))
        return RiskAssessment(
            value=self._value,
            level=level,
            name=meta["name"],
            color=meta["color"],
            advice=meta["advice"],
            progress=progress,
        )
