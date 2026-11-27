"""Regression tests for observed audit failures, using conftest's isolated database."""
import json
import math

import numpy as np
import pandas as pd
import pytest

from app.engines.data.profile import profile_dataframe
from tests.conftest import ok, run_jobs_until


def csv_file(client, name, data):
    return ok(client.post("/api/v1/files/upload", files={"file": (name, data.encode("utf-8"))}))


@pytest.mark.parametrize("values", [
    {"x": ["A", "B"], "y": [np.nan, np.nan], "z": [1, 2]},
    {"x": ["A", "B"], "y": [1, 1], "z": [2, 3]},
    {"x": ["A", "B"], "y": [np.inf, -np.inf], "z": [2, 3]},
])
def test_degenerate_profiles_are_strict_json(values):
    result = profile_dataframe(pd.DataFrame(values))
    json.dumps(result, allow_nan=False)
    if not np.isfinite(values["y"]).all():
        assert result["numeric_stats"]["y"]["count"] == 0
        assert result["numeric_stats"]["y"]["mean"] is None
    assert result["correlation"]["matrix"][0][1] is None


def test_degenerate_profile_api(auth):
    for i, raw in enumerate(["x,y,z\nA,,1\nB,,2\n", "x,y,z\nA,1,2\nB,1,3\n"]):
        f = csv_file(auth, f"degenerate-{i}.csv", raw)
        r = auth.post("/api/v1/charts/data/profile", json={"file_id": f["id"]})
        assert r.status_code == 200, r.text
        assert r.json()["data"]["correlation"]["matrix"][0][1] is None


@pytest.mark.parametrize("values", [[1e308, 1e308], [-1e308, 1e308]])
def test_extreme_finite_profile_does_not_overflow_histogram(values):
    result = profile_dataframe(pd.DataFrame({"y": values}))
    json.dumps(result, allow_nan=False)
    assert sum(result["histograms"]["y"]["counts"]) == 2
    assert all(math.isfinite(v) for v in result["histograms"]["y"]["edges"])
    assert math.isfinite(result["numeric_stats"]["y"]["mean"])


def test_update_rebinds_source_and_recovers_warnings(auth):
    a = csv_file(auth, "source-a.csv", "x,y\nA,10\nB,20\n")
    b = csv_file(auth, "source-b.csv", "x,y\nA,100\nB,200\n")
    spec = {"chart_type": "bar", "x_field": "x", "y_fields": ["y"], "dpi": 72}
    created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": a["id"], "spec": spec}))
    first = run_jobs_until(created["job"]["id"])
    assert first["status"] == "SUCCEEDED", first
    chart_id = first["result_data"]["chart_id"]
    update = ok(auth.put(f"/api/v1/charts/{chart_id}", json={"source_file_id": b["id"], "spec": spec}))
    done = run_jobs_until(update["job"]["id"])
    assert done["status"] == "SUCCEEDED", done
    saved = ok(auth.get(f"/api/v1/charts/{chart_id}"))
    assert saved["source_file_id"] == b["id"]
    assert saved["render_metadata"]["source_sha256"] == b["sha256"]
    assert "render_warnings" in saved
    # POST /generate with chart_id must obey the same source contract.
    rebound = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": a["id"], "chart_id": chart_id, "spec": spec}))
    assert run_jobs_until(rebound["job"]["id"])["status"] == "SUCCEEDED"
    assert ok(auth.get(f"/api/v1/charts/{chart_id}"))["source_file_id"] == a["id"]


def test_update_rejects_foreign_source(auth, other_client):
    a = csv_file(auth, "own.csv", "x,y\nA,10\nB,20\n")
    other = csv_file(other_client, "other.csv", "x,y\nA,100\nB,200\n")
    spec = {"chart_type": "bar", "x_field": "x", "y_fields": ["y"], "dpi": 72}
    j = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": a["id"], "spec": spec}))
    chart_id = run_jobs_until(j["job"]["id"])["result_data"]["chart_id"]
    r = auth.put(f"/api/v1/charts/{chart_id}", json={"source_file_id": other["id"], "spec": spec})
    assert r.status_code == 403


def graph(nodes=None, edges=None):
    return {"version": 3, "coordinate_space": "absolute", "nodes": nodes or [
        {"id": "g", "type": "dl-group", "position": {"x": 100, "y": 100}, "data": {"nodeType": "group", "label": "group"}},
        {"id": "c", "type": "dl-process", "parentId": "g", "position": {"x": 120, "y": 140}, "data": {"label": "child"}},
    ], "edges": edges or []}


def test_graph_roundtrip_preserves_absolute_parent(auth):
    created = ok(auth.post("/api/v1/diagrams", json={"name": "parent graph", "graph_data": graph()}))
    saved = ok(auth.get("/api/v1/diagrams/" + created["id"]))["graph_data"]
    assert saved["nodes"][1]["parentId"] == "g"
    assert saved["nodes"][1]["position"] == {"x": 120, "y": 140}
    assert saved["coordinate_space"] == "absolute"


@pytest.mark.parametrize("mutate", [
    lambda g: g["nodes"].append(dict(g["nodes"][0])),
    lambda g: g["edges"].append({"id": "bad", "source": "c", "target": "missing"}),
    lambda g: g["nodes"][0].update(parentId="c"),
    lambda g: g["nodes"][1]["data"].update(fill='red" onload="alert(1)'),
    lambda g: g["nodes"][1]["data"].update(fill='#12345'),
    lambda g: g["nodes"][1]["data"].update(fill='notacolor'),
    lambda g: g["nodes"][1]["data"].update(width=-1),
    lambda g: g["nodes"][1]["position"].update(x="invalid"),
    lambda g: g["nodes"][1].update(data=[1, 2]),
    lambda g: g["nodes"][1]["data"].update(nodeType=12),
    lambda g: g["nodes"].append(None),
])
def test_invalid_graph_rejected_at_boundary(auth, mutate):
    g = graph()
    mutate(g)
    r = auth.post("/api/v1/diagrams", json={"name": "invalid", "graph_data": g})
    assert r.status_code == 422, r.text


def test_invalid_export_graph_returns_422(auth):
    r = auth.post("/api/v1/diagrams/export", json={"nodes": [{"data": {}}], "edges": []})
    assert r.status_code == 422


@pytest.mark.parametrize("config", [{"palette": []}, {"palette": ["not-a-color"]}, {"axis_width": -1}, {"axis_size": "large"}, {"unknown": True}])
def test_invalid_custom_themes_rejected(auth, config):
    r = auth.post("/api/v1/charts/themes", json={"name": "bad theme", "config": config})
    assert r.status_code == 422, r.text


def test_relative_graph_is_normalized_without_mutating_input():
    from app.schemas.graph import GraphSpec
    raw = graph()
    raw["coordinate_space"] = "relative"
    raw["nodes"][1]["position"] = {"x": 20, "y": 40}
    normalized = GraphSpec.model_validate(raw).graph_data()
    assert normalized["nodes"][1]["position"] == {"x": 120, "y": 140}
    assert raw["nodes"][1]["position"] == {"x": 20, "y": 40}


def test_late_chart_job_cannot_replace_newer_request(auth):
    f = csv_file(auth, "ordered.csv", "x,y\nA,1\nB,2\n")
    spec = {"chart_type": "bar", "x_field": "x", "y_fields": ["y"], "dpi": 72}
    first = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": spec}))
    chart_id = run_jobs_until(first["job"]["id"])["result_data"]["chart_id"]
    old = ok(auth.put(f"/api/v1/charts/{chart_id}", json={"spec": dict(spec, chart_name="superseded")}))
    latest = ok(auth.put(f"/api/v1/charts/{chart_id}", json={"spec": dict(spec, chart_name="latest")}))
    old_done = run_jobs_until(old["job"]["id"])
    assert old_done["status"] in ("FAILED", "CANCELLED")
    assert run_jobs_until(latest["job"]["id"])["status"] == "SUCCEEDED"
    assert ok(auth.get(f"/api/v1/charts/{chart_id}"))["chart_name"] == "latest"


def test_failed_export_batch_keeps_previous_chart_and_cleans_new_files(auth, monkeypatch):
    from sqlalchemy import select
    from app.api.v1 import files as file_api
    from app.infrastructure.database.session import SessionLocal
    from app.infrastructure.storage import local as storage
    from app.models import File
    f = csv_file(auth, "atomic.csv", "x,y\nA,1\nB,2\n")
    spec = {"chart_type": "bar", "x_field": "x", "y_fields": ["y"], "dpi": 72}
    first = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": spec}))
    chart_id = run_jobs_until(first["job"]["id"])["result_data"]["chart_id"]
    before = ok(auth.get(f"/api/v1/charts/{chart_id}"))
    with SessionLocal() as db:
        old_keys = set(db.scalars(select(File.storage_key)).all())
    write = file_api.register_file
    calls = []
    def fail_second(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise OSError("injected storage failure")
        return write(*args, **kwargs)
    monkeypatch.setattr(file_api, "register_file", fail_second)
    update = ok(auth.put(f"/api/v1/charts/{chart_id}", json={"spec": dict(spec, chart_name="must not publish")}))
    assert run_jobs_until(update["job"]["id"])["status"] == "FAILED"
    after = ok(auth.get(f"/api/v1/charts/{chart_id}"))
    assert after["chart_name"] == before["chart_name"]
    for fmt in ("svg", "png", "pdf", "tiff"):
        assert after[f"{fmt}_file_id"] == before[f"{fmt}_file_id"]
        assert auth.get(f"/api/v1/files/{after[f'{fmt}_file_id']}/download").status_code == 200
    with SessionLocal() as db:
        assert set(db.scalars(select(File.storage_key)).all()) == old_keys
    existing = {str(p.relative_to(storage.settings.storage_path)).replace("\\", "/")
                for p in storage.settings.storage_path.rglob("*") if p.is_file()}
    assert existing == {key.replace("\\", "/") for key in old_keys}
