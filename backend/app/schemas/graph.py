"""Versioned graph boundary validation; v2 and legacy Vue Flow graphs remain readable."""
import re
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator
from matplotlib.colors import to_rgba, to_hex

NODE_TYPES = {"start", "end", "process", "decision", "input", "output", "database", "model", "service", "group", "note"}


def validate_color(value):
    if value is None:
        return value
    if not isinstance(value, str):
        raise ValueError("颜色格式无效")
    if value == "none":
        return value
    if value == "transparent":
        return "#00000000"
    try:
        if re.fullmatch(r"rgba?\([\d.,%\s]+\)", value):
            parts = value[value.index("(") + 1:-1].split(",")
            if len(parts) not in (3, 4):
                raise ValueError()
            channels = [float(p.strip().rstrip("%")) / (100 if "%" in p else 255) for p in parts[:3]]
            alpha = float(parts[3].strip().rstrip("%")) / (100 if "%" in parts[3] else 1) if len(parts) == 4 else 1
            rgba = (*channels, alpha)
            if not all(math.isfinite(v) and 0 <= v <= 1 for v in rgba):
                raise ValueError()
        else:
            rgba = to_rgba(value)
        return to_hex(rgba, keep_alpha=rgba[3] < 1)
    except (ValueError, TypeError):
        raise ValueError("颜色格式无效")


class Position(BaseModel):
    x: FiniteFloat = Field(default=0, ge=-1_000_000, le=1_000_000)
    y: FiniteFloat = Field(default=0, ge=-1_000_000, le=1_000_000)


class NodeData(BaseModel):
    model_config = ConfigDict(extra="allow")
    nodeType: str = "process"
    label: str = Field(default="", max_length=4000)
    subtitle: str = Field(default="", max_length=4000)
    width: FiniteFloat | None = Field(default=None, ge=40, le=2000)
    height: FiniteFloat | None = Field(default=None, ge=24, le=2000)
    fontSize: FiniteFloat | None = Field(default=None, ge=6, le=72)
    strokeWidth: FiniteFloat | None = Field(default=None, ge=0.1, le=12)
    fill: str | None = None
    stroke: str | None = None
    textColor: str | None = None

    @model_validator(mode="after")
    def check(self):
        if self.nodeType not in NODE_TYPES:
            raise ValueError(f"未知节点类型: {self.nodeType}")
        for field in ("fill", "stroke", "textColor"):
            setattr(self, field, validate_color(getattr(self, field)))
        return self


class GraphNode(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str = Field(min_length=1, max_length=200)
    type: str = "dl-process"
    position: Position = Field(default_factory=Position)
    data: NodeData = Field(default_factory=NodeData)
    parentId: str | None = None

    @model_validator(mode="before")
    @classmethod
    def legacy(cls, value):
        if not isinstance(value, dict):
            raise ValueError("节点必须为对象")
        value = dict(value)
        if value.get("data") is not None and not isinstance(value["data"], dict):
            raise ValueError("节点 data 必须为对象")
        data = dict(value.get("data") or {})
        raw_type = str(value.get("type") or "process").removeprefix("dl-")
        data.setdefault("nodeType", raw_type if raw_type in NODE_TYPES else "process")
        if not isinstance(data["nodeType"], str):
            raise ValueError("节点类型必须为字符串")
        data.setdefault("label", value.get("label") or "")
        value["data"] = data
        value["type"] = "dl-" + data["nodeType"]
        if value.get("parentNode") and not value.get("parentId"):
            value["parentId"] = value["parentNode"]
        return value


class EdgeData(BaseModel):
    model_config = ConfigDict(extra="allow")
    arrow: Literal["end", "both", "none"] = "end"
    edgeStyle: Literal["orthogonal", "straight", "bezier"] = "orthogonal"
    width: FiniteFloat | None = Field(default=None, ge=0.1, le=12)
    color: str | None = None
    dashed: bool = False

    @model_validator(mode="after")
    def check(self):
        self.color = validate_color(self.color)
        return self


class GraphEdge(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str = Field(min_length=1, max_length=500)
    source: str
    target: str
    type: str = "dl"
    label: str = Field(default="", max_length=4000)
    sourceHandle: Literal["top", "bottom", "left", "right"] | None = None
    targetHandle: Literal["top", "bottom", "left", "right"] | None = None
    data: EdgeData = Field(default_factory=EdgeData)

    @model_validator(mode="before")
    @classmethod
    def legacy(cls, value):
        if not isinstance(value, dict):
            raise ValueError("连线必须为对象")
        value = dict(value)
        value.setdefault("id", f"e-{value.get('source')}-{value.get('target')}")
        if value.get("data") is not None and not isinstance(value["data"], dict):
            raise ValueError("连线 data 必须为对象")
        if value.get("style") is not None and not isinstance(value["style"], dict):
            raise ValueError("连线 style 必须为对象")
        data = dict(value.get("data") or {})
        old_type = value.get("type")
        data.setdefault("edgeStyle", "straight" if old_type == "straight" else "bezier" if old_type in ("bezier", "default") else "orthogonal")
        style = value.get("style") or {}
        for field, old in (("color", "stroke"), ("width", "strokeWidth")):
            if data.get(field) is None and style.get(old) is not None:
                data[field] = style[old]
        if "dashed" not in data and style.get("strokeDasharray"):
            data["dashed"] = True
        value.update(type="dl", data=data)
        return value


class GraphSpec(BaseModel):
    model_config = ConfigDict(extra="allow")
    version: int = Field(default=2, ge=1, le=3)
    coordinate_space: Literal["absolute", "relative"] = "absolute"
    theme: Literal["academic", "engineering", "minimal"] = "academic"
    direction: Literal["TB", "LR", "BT", "RL"] = "TB"
    nodes: list[GraphNode] = Field(default_factory=list, max_length=200)
    edges: list[GraphEdge] = Field(default_factory=list, max_length=400)

    @model_validator(mode="after")
    def check_structure(self):
        by_id = {node.id: node for node in self.nodes}
        if len(by_id) != len(self.nodes):
            raise ValueError("节点 ID 必须唯一")
        if len({edge.id for edge in self.edges}) != len(self.edges):
            raise ValueError("连线 ID 必须唯一")
        for edge in self.edges:
            if edge.source not in by_id or edge.target not in by_id:
                raise ValueError(f"连线 {edge.id} 引用了不存在的节点")
        for node in self.nodes:
            seen = {node.id}
            parent = node.parentId
            while parent:
                if parent not in by_id or by_id[parent].data.nodeType != "group":
                    raise ValueError(f"节点 {node.id} 的父节点必须为有效分组")
                if parent in seen:
                    raise ValueError("分组不能循环嵌套")
                seen.add(parent)
                parent = by_id[parent].parentId
        # Canonical storage/export always use absolute positions.
        if self.coordinate_space == "relative":
            original = {n.id: (n.position.x, n.position.y) for n in self.nodes}
            for node in self.nodes:
                x, y = original[node.id]
                parent = node.parentId
                while parent:
                    px, py = original[parent]
                    x += px
                    y += py
                    parent = by_id[parent].parentId
                node.position = Position(x=x, y=y)
            self.coordinate_space = "absolute"
        return self

    def graph_data(self):
        return self.model_dump(exclude_none=True)
