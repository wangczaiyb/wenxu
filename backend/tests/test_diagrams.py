from tests.conftest import ok


def _graph():
    return {
        "name": "测试流程图",
        "theme": "academic",
        "nodes": [
            {"id": "s", "type": "dl-start", "position": {"x": 0, "y": 0},
             "data": {"nodeType": "start", "label": "开始", "width": 140, "height": 46}},
            {"id": "p", "type": "dl-process", "position": {"x": 0, "y": 120},
             "data": {"nodeType": "process", "label": "处理步骤", "width": 168, "height": 56}},
            {"id": "d", "type": "dl-decision", "position": {"x": 0, "y": 240},
             "data": {"nodeType": "decision", "label": "是否通过？", "width": 156, "height": 92}},
        ],
        "edges": [
            {"id": "e1", "source": "s", "target": "p", "sourceHandle": "bottom", "targetHandle": "top",
             "label": "", "data": {"arrow": "end", "edgeStyle": "orthogonal"}},
            {"id": "e2", "source": "p", "target": "d", "sourceHandle": "bottom", "targetHandle": "top",
             "label": "是", "data": {"arrow": "end", "edgeStyle": "orthogonal"}},
            {"id": "e3", "source": "d", "target": "p", "sourceHandle": "right", "targetHandle": "right",
             "label": "否：重试", "data": {"arrow": "end", "edgeStyle": "orthogonal", "dashed": True}},
        ],
    }


def test_diagram_crud_and_isolation(auth, other_client):
    created = ok(auth.post("/api/v1/diagrams", json={"name": "CRUD 图", "graph_data": _graph()}))
    assert created["name"] == "CRUD 图"
    detail = ok(auth.get(f"/api/v1/diagrams/{created['id']}"))
    assert len(detail["graph_data"]["nodes"]) == 3
    updated = ok(auth.put(f"/api/v1/diagrams/{created['id']}", json={"name": "更新图", "graph_data": _graph()}))
    assert updated["name"] == "更新图"
    assert other_client.get(f"/api/v1/diagrams/{created['id']}").status_code == 403
    ok(auth.delete(f"/api/v1/diagrams/{created['id']}"))
    assert auth.get(f"/api/v1/diagrams/{created['id']}").status_code == 404


def test_diagram_pdf_export(auth):
    body = _graph()
    r = auth.post("/api/v1/diagrams/export", json=body)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/pdf")
    assert r.content.startswith(b"%PDF")
    assert len(r.content) > 4000


def test_diagram_pdf_export_validation(auth):
    r = auth.post("/api/v1/diagrams/export", json={"name": "空", "nodes": [], "edges": []})
    assert r.status_code == 422
    too_many = {"name": "过大", "nodes": [{"id": str(i), "position": {"x": 0, "y": 0}, "data": {}} for i in range(201)], "edges": []}
    assert auth.post("/api/v1/diagrams/export", json=too_many).status_code == 422
