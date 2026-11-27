import io
import re

import pytest
from docx import Document
from pydantic import ValidationError as ModelError

from app.core.errors import AppError
from app.engines.visual.figure_studio import FIGURES, build_figure, classify
from app.schemas.figure import FigureBrief
from tests.conftest import ok


def brief(**changes):
    value = {"title":"研究框架", "paper_text":"输入数据：观测样本\n编码器：表示提取\n融合模型：融合表示\n预测输出：预测结果"}
    value.update(changes)
    return FigureBrief.model_validate(value)


@pytest.mark.parametrize("text,expected", [
    ("We propose a method", "method"), ("机制分析与消融 ablation", "mechanism"),
    ("benchmark 评测基准", "benchmark"), ("scaling law 计算预算", "empirical"),
    ("具身机器人 perception", "robotics"), ("clinical 医疗医学", "application"),
    ("survey 综述 taxonomy", "survey"),
])
def test_research_type(text, expected):
    assert classify(text)[0] == expected


@pytest.mark.parametrize("kind", FIGURES)
@pytest.mark.parametrize("count", [2, 5, 12])
def test_layout_has_no_overlapping_modules_or_clipped_groups(kind, count):
    modules = [{"label":f"模块{i+1}","role":"model" if i%2 else "process"} for i in range(count)]
    result = build_figure(brief(modules=modules, figure_type=kind))
    graph = result["graph_data"]
    nodes = [n for n in graph["nodes"] if n["data"]["nodeType"] != "group"]
    groups = {n["id"]:n for n in graph["nodes"] if n["data"]["nodeType"] == "group"}
    assert len(nodes) == count
    for i,a in enumerate(nodes):
        x,y = a["position"].values()
        for b in nodes[i+1:]:
            bx,by = b["position"].values()
            assert not (x < bx+230 and x+230 > bx and y < by+100 and y+100 > by), (kind,count,a,b)
        if a.get("parentId"):
            parent = groups[a["parentId"]]
            px,py = parent["position"].values()
            assert x >= px and y >= py+28
            assert x+230 <= px+parent["data"]["width"]
            assert y+100 <= py+parent["data"]["height"]
    assert "No photorealism" in result["prompt"]
    assert result["analysis"]["source_sha256"]


def test_rules_preserve_source_and_warn_on_inferred_connections():
    result = build_figure(brief())
    assert result["analysis"]["mode"] == "rules"
    assert result["analysis"]["source_excerpts"][0] == "输入数据：观测样本"
    assert any("连线" in warning for warning in result["warnings"])
    assert all(n["data"]["label"] in result["brief"]["paper_text"] for n in result["graph_data"]["nodes"] if n["id"].startswith("m"))


def test_explicit_connections_and_empty_independent_panels():
    modules = [{"label":"A"},{"label":"B"},{"label":"C","emphasis":True}]
    result = build_figure(brief(modules=modules, connections=[[1,3],[2,3]]))
    assert [(e["source"],e["target"]) for e in result["graph_data"]["edges"]] == [("m1","m3"),("m2","m3")]
    assert not result["warnings"]
    assert build_figure(brief(modules=modules,connections=[]))["graph_data"]["edges"] == []
    with pytest.raises(ModelError): brief(modules=modules,connections=[[1,4]])
    with pytest.raises(ModelError): brief(modules=modules,connections=[[1,2],[1,2]])


def test_llm_is_not_silently_simulated():
    with pytest.raises(AppError, match="未配置文本模型"):
        build_figure(brief(use_llm=True))


def test_figures_api_save_restore_and_permissions(auth, other_client):
    cat = ok(auth.get("/api/v1/figures/catalog"))
    assert len(cat["figure_types"]) == 11 and not cat["image_provider"]["available"]
    result = ok(auth.post("/api/v1/figures/plan",json=brief().model_dump()))
    assert result["graph_data"]["nodes"]
    saved = ok(auth.post("/api/v1/figures",json={"brief":result["brief"],"prompt":"Reviewed prompt", "output":{"width_mm":85,"aspect":1,"dpi":600}}))
    reopened = ok(auth.get("/api/v1/diagrams/"+saved["id"]))
    metadata = reopened["graph_data"]["figure_studio"]
    assert metadata["prompt"] == "Reviewed prompt"
    assert metadata["output"] == {"width_mm":85,"aspect":1,"dpi":600}
    assert other_client.get("/api/v1/diagrams/"+saved["id"]).status_code == 403
    updated = ok(auth.post("/api/v1/figures",json={"diagram_id":saved["id"],"brief":result["brief"],"prompt":"Updated prompt"}))
    assert updated["id"] == saved["id"]
    assert updated["graph_data"]["figure_studio"]["prompt"] == "Updated prompt"
    assert other_client.post("/api/v1/figures",json={"diagram_id":saved["id"],"brief":result["brief"]}).status_code == 403
    graph = updated["graph_data"]
    graph["nodes"][0]["position"]["x"] += 50
    positioned = ok(auth.post("/api/v1/figures",json={"diagram_id":saved["id"],"brief":result["brief"],"graph_data":graph}))
    assert positioned["graph_data"]["nodes"][0]["position"] == graph["nodes"][0]["position"]


def test_import_actual_txt_docx_and_reject_unsupported_pdf(auth):
    txt = ok(auth.post("/api/v1/figures/extract",files={"file":("paper.txt","输入数据\n模型推理".encode(),"text/plain")}))
    assert txt["text"] == "输入数据\n模型推理"
    doc = Document(); doc.add_paragraph("研究方法"); doc.add_paragraph("模型输出")
    stream = io.BytesIO();doc.save(stream)
    parsed=ok(auth.post("/api/v1/figures/extract",files={"file":("paper.docx",stream.getvalue(),"application/octet-stream")}))
    assert "研究方法" in parsed["text"]
    assert auth.post("/api/v1/figures/extract",files={"file":("paper.pdf",b"%PDF-1.5","application/pdf")}).status_code == 422
    assert auth.post("/api/v1/figures/extract",files={"file":("bad.txt",b"\xff\xfe","text/plain")}).status_code == 422


def test_pdf_uses_requested_physical_page_and_still_contains_vectors(auth):
    graph=build_figure(brief())["graph_data"]
    response=auth.post("/api/v1/diagrams/export",json={"nodes":graph["nodes"],"edges":graph["edges"],"page_width_mm":180,"page_aspect":16/9})
    assert response.status_code == 200
    box = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)",response.content)
    assert box, response.content[:100]
    assert float(box[1]) == pytest.approx(180/25.4*72,abs=.001)
    assert float(box[2]) == pytest.approx(180/(16/9)/25.4*72,abs=.001)
    assert b"/Subtype /Image" not in response.content
    assert auth.post("/api/v1/diagrams/export",json={"nodes":graph["nodes"],"page_width_mm":0}).status_code == 422
