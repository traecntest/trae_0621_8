"""剧本引擎：节点驱动模式，管理所有诈骗场景的逻辑流程。

每个骗局场景都是一个 JSON 文件，定义了对话节点、选项分支和跳转逻辑。
当用户点击某个选项时，引擎读取该选项的风险权重，调用风险评估模块计算
累计风险等级，并推进到下一节点。
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable, List, Optional

from app.controllers.risk_assessor import RiskAssessment, RiskAssessor
from app.core.config import SCENARIO_DIR
from app.models.scenario import (
    DrillResult,
    EndType,
    Node,
    Option,
    Scenario,
)


@dataclass
class StepRecord:
    """单步演练记录，用于回放与持久化。"""
    node_id: str
    speaker: str
    text: str
    option_text: str
    option_tag: str
    risk_delta: int
    cumulative_risk: int


class ScriptEngine:
    """剧本引擎：加载场景、驱动节点跳转、协同风险评估。"""

    def __init__(self, assessor: Optional[RiskAssessor] = None,
                 scenario_dir: str = SCENARIO_DIR) -> None:
        self._assessor = assessor or RiskAssessor()
        self._scenario_dir = scenario_dir
        self._scenario: Optional[Scenario] = None
        self._current: Optional[Node] = None
        self._steps: List[StepRecord] = []
        self._on_node_changed: List[Callable[[Node, RiskAssessment], None]] = []
        self._on_ended: List[Callable[[DrillResult], None]] = []

    # ---------- 订阅 ----------
    def on_node_changed(self, cb: Callable[[Node, RiskAssessment], None]) -> None:
        self._on_node_changed.append(cb)

    def on_ended(self, cb: Callable[[DrillResult], None]) -> None:
        self._on_ended.append(cb)

    # ---------- 场景加载 ----------
    def available_scenarios(self) -> List[Scenario]:
        scenarios: List[Scenario] = []
        if not os.path.isdir(self._scenario_dir):
            return scenarios
        for fname in sorted(os.listdir(self._scenario_dir)):
            if not fname.endswith(".json"):
                continue
            try:
                scenarios.append(Scenario.from_file(
                    os.path.join(self._scenario_dir, fname)))
            except (KeyError, ValueError):
                continue
        return scenarios

    # ---------- 演练控制 ----------
    @property
    def assessor(self) -> RiskAssessor:
        return self._assessor

    @property
    def scenario(self) -> Optional[Scenario]:
        return self._scenario

    @property
    def current_node(self) -> Optional[Node]:
        return self._current

    @property
    def current_risk(self) -> RiskAssessment:
        return self._assessor.assess()

    @property
    def steps(self) -> List[StepRecord]:
        return list(self._steps)

    @property
    def is_started(self) -> bool:
        return self._scenario is not None and self._current is not None

    @property
    def is_finished(self) -> bool:
        return self._current is not None and self._current.is_end

    def start(self, scenario: Scenario) -> Node:
        """开始一场演练，返回起始节点。"""
        self._scenario = scenario
        self._assessor.reset()
        self._steps.clear()
        self._current = scenario.get_node(scenario.start_node)
        self._notify_node_changed()
        return self._current

    def needs_calm(self) -> bool:
        """当前节点是否需要触发冷静机制。"""
        return self._current is not None and self._current.calm

    def select_option(self, index: int) -> Optional[Node]:
        """选择某选项，累计风险并跳转。返回新节点（若结束则仍返回终态节点）。"""
        if self._current is None or self._current.is_end:
            return self._current
        if not (0 <= index < len(self._current.options)):
            raise IndexError("选项序号越界")

        option: Option = self._current.options[index]
        assessment = self._assessor.add(option.risk)

        self._steps.append(StepRecord(
            node_id=self._current.id,
            speaker=self._current.speaker.value,
            text=self._current.text,
            option_text=option.text,
            option_tag=option.tag,
            risk_delta=option.risk,
            cumulative_risk=assessment.value,
        ))

        self._current = self._scenario.get_node(option.next)
        self._notify_node_changed()

        if self.is_finished:
            self._notify_ended()
        return self._current

    # ---------- 结果 ----------
    def build_result(self) -> DrillResult:
        if self._scenario is None or self._current is None:
            raise RuntimeError("演练尚未开始或未结束")
        assessment = self.current_risk
        end_type = self._current.end_type
        passed = end_type == EndType.SAFE or (
            end_type == EndType.PARTIAL and not assessment.is_dangerous)
        steps = [
            {
                "node_id": s.node_id,
                "speaker": s.speaker,
                "text": s.text,
                "option_text": s.option_text,
                "option_tag": s.option_tag,
                "risk_delta": s.risk_delta,
                "cumulative_risk": s.cumulative_risk,
            }
            for s in self._steps
        ]
        return DrillResult(
            scenario_id=self._scenario.id,
            scenario_title=self._scenario.title,
            final_risk=assessment.value,
            level_name=assessment.name,
            end_type=end_type,
            passed=passed,
            steps=steps,
        )

    # ---------- 内部通知 ----------
    def _notify_node_changed(self) -> None:
        for cb in self._on_node_changed:
            cb(self._current, self.current_risk)

    def _notify_ended(self) -> None:
        try:
            result = self.build_result()
        except RuntimeError:
            return
        for cb in self._on_ended:
            cb(result)
