"""剧本数据模型：解析 JSON 剧本为领域对象。

剧本采用节点驱动模式，每个场景为一个 JSON 文件，定义对话节点、选项分支与跳转逻辑。
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class Speaker(str, Enum):
    """发言者类型。"""
    SCAMMER = "scammer"
    USER = "user"
    SYSTEM = "system"


class EndType(str, Enum):
    """结局类型。"""
    NONE = "none"
    SAFE = "safe"
    CAUGHT = "caught"
    PARTIAL = "partial"


@dataclass(frozen=True)
class Option:
    """对话选项：用户点击后跳转并累计风险。"""
    text: str
    next: str
    risk: int = 0
    tag: str = ""


@dataclass(frozen=True)
class Node:
    """对话节点。"""
    id: str
    speaker: Speaker
    text: str
    name: str = ""
    calm: bool = False
    end_type: EndType = EndType.NONE
    options: List[Option] = field(default_factory=list)

    @property
    def is_end(self) -> bool:
        return self.end_type != EndType.NONE or len(self.options) == 0


@dataclass(frozen=True)
class Scenario:
    """完整诈骗场景剧本。"""
    id: str
    title: str
    description: str
    difficulty: str
    tags: List[str]
    red_flags: List[str]
    start_node: str
    nodes: Dict[str, Node]

    def get_node(self, node_id: str) -> Node:
        if node_id not in self.nodes:
            raise KeyError(f"剧本 {self.id} 中找不到节点 {node_id}")
        return self.nodes[node_id]

    @classmethod
    def from_dict(cls, data: dict) -> "Scenario":
        sid = data["id"]
        title = data["title"]
        description = data.get("description", "")
        difficulty = data.get("difficulty", "medium")
        tags = data.get("tags", [])
        red_flags = data.get("red_flags", [])
        start_node = data["start_node"]
        nodes: Dict[str, Node] = {}
        for nid, nd in data["nodes"].items():
            speaker = Speaker(nd.get("speaker", "scammer"))
            end_type = EndType(nd.get("end_type", "none"))
            options = [
                Option(
                    text=op["text"],
                    next=op["next"],
                    risk=int(op.get("risk", 0)),
                    tag=op.get("tag", ""),
                )
                for op in nd.get("options", [])
            ]
            nodes[nid] = Node(
                id=nid,
                speaker=speaker,
                text=nd.get("text", ""),
                name=nd.get("name", ""),
                calm=bool(nd.get("calm", False)),
                end_type=end_type,
                options=options,
            )
        return cls(
            id=sid,
            title=title,
            description=description,
            difficulty=difficulty,
            tags=tags,
            red_flags=red_flags,
            start_node=start_node,
            nodes=nodes,
        )

    @classmethod
    def from_file(cls, path: str) -> "Scenario":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)


@dataclass
class DrillResult:
    """单次演练结果，用于持久化与报告生成。"""
    scenario_id: str
    scenario_title: str
    final_risk: int
    level_name: str
    end_type: EndType
    passed: bool
    steps: List[dict] = field(default_factory=list)
