"""Research illustration briefs, independent of measured-data ChartSpec."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ResearchType = Literal["auto", "method", "mechanism", "benchmark", "empirical", "robotics", "application", "survey"]
FigureType = Literal["auto", "overview", "architecture", "mechanism", "feedback", "panels", "trends", "evaluation", "comparison", "data_pipeline", "application", "taxonomy"]


class FigureModule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = Field(min_length=1, max_length=60)
    subtitle: str = Field(default="", max_length=100)
    role: Literal["input", "process", "model", "output", "database", "decision"] = "process"
    emphasis: bool = False


class FigureBrief(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(default="论文方法概览", min_length=1, max_length=100)
    paper_text: str = Field(default="", max_length=24000)
    research_type: ResearchType = "auto"
    figure_type: FigureType = "auto"
    palette: Literal["research", "pastel", "teal", "colorblind", "mono"] = "research"
    language: Literal["zh", "en"] = "zh"
    modules: list[FigureModule] = Field(default_factory=list, max_length=12)
    # User-authored directed edges use 1-based indices. None requests draft topology;
    # [] deliberately makes independent panels with no causal claims.
    connections: list[tuple[int, int]] | None = Field(default=None, max_length=40)
    use_llm: bool = False

    @model_validator(mode="after")
    def check(self):
        if not self.paper_text.strip() and not self.modules:
            raise ValueError("请粘贴论文内容或填写至少两个模块")
        if self.modules and len(self.modules) < 2:
            raise ValueError("至少需要两个模块")
        if any(not m.label.strip() for m in self.modules):
            raise ValueError("模块名称不能为空白")
        if self.connections is not None and not self.modules:
            raise ValueError("自定义连线需要先填写模块")
        for source, target in self.connections or []:
            if not (1 <= source <= len(self.modules) and 1 <= target <= len(self.modules)) or source == target:
                raise ValueError("连线编号必须引用不同的现有模块（从1开始）")
        if len(set(self.connections or [])) != len(self.connections or []):
            raise ValueError("连线不能重复")
        return self
