"""Independent data/geometry oracles for the technical audit counterexamples."""
import io
import xml.etree.ElementTree as ET

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba
from PIL import Image
from pypdf import PdfReader

from app.core.errors import ValidationError
from app.engines.visual import generator as g


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def figure(df, **kwargs):
    spec = g.ChartSpecModel(**kwargs)
    return g._build_figure(df, spec, g.resolve_theme("nature", {}), [])


def test_categorical_lines_share_positions_and_keep_missing_gap():
    fig, (ax,) = figure(pd.DataFrame({"x": ["A", "B", "C"], "y1": [1, np.nan, 3], "y2": [4, 5, 6]}),
                        chart_type="line", x_field="x", y_fields=["y1", "y2"])
    for line in ax.lines:
        np.testing.assert_array_equal(line.get_xdata(orig=False), [0, 1, 2])
    assert np.isnan(ax.lines[0].get_ydata()[1])
    assert [t.get_text() for t in ax.get_xticklabels()] == ["A", "B", "C"]


def test_duplicate_categories_and_explicit_missing_field():
    _, (ax,) = figure(pd.DataFrame({"x": ["B", "A", "B", "C"], "y": [1, 2, 3, 4]}),
                     chart_type="line", x_field="x", y_fields=["y"])
    np.testing.assert_array_equal(ax.lines[0].get_xdata(), [0, 1, 0, 2])
    assert [t.get_text() for t in ax.get_xticklabels()] == ["B", "A", "C"]
    with pytest.raises(ValidationError, match="MISSING"):
        figure(pd.DataFrame({"y": [1, 2]}), chart_type="line", x_field="MISSING", y_fields=["y"])


def test_missing_category_is_not_zero():
    _, (ax,) = figure(pd.DataFrame({"x": ["A", "B"], "y": [np.nan, 8]}),
                     chart_type="bar", x_field="x", y_fields=["y"])
    assert np.isnan(ax.patches[0].get_height())
    assert ax.patches[1].get_height() == 8


@pytest.mark.parametrize("y", [[1, 1], [0, 0]])
def test_one_class_roc_and_ap_are_undefined(y):
    for func in [g._roc_points, g._pr_points]:
        with pytest.raises(ValidationError, match="正类与负类"):
            func(np.array(y), np.array([.2, .8]))


def test_missing_classification_data_is_paired_and_index_safe():
    df = pd.DataFrame({"truth": [0, 1, 0, 1], "score": [.1, np.nan, .2, .8], "group": ["M"] * 4}, index=[10, 20, 30, 40])
    _, (ax,) = figure(df, chart_type="roc", x_field="truth", y_fields=["score"], group_field="group")
    assert "AUC=1.000" in ax.lines[0].get_label()
    assert "N=3" in ax.lines[0].get_label()
    with pytest.raises(ValidationError, match="缺失"):
        g._binary_labels(pd.Series(["no", "yes", None]))


def test_text_positive_label_is_explicit():
    with pytest.raises(ValidationError, match="positive_label"):
        g._binary_labels(pd.Series(["negative", "positive"]))
    np.testing.assert_array_equal(g._binary_labels(pd.Series(["negative", "positive"]), "positive"), [0, 1])


def threshold_ap_oracle(truth, score):
    # Deliberately independent mask-based oracle; production uses cumulative
    # sorted threshold groups. Recall increments are paired with each threshold.
    previous, result = 0., 0.
    for threshold in sorted(set(score), reverse=True):
        selected = score >= threshold
        recall = ((truth == 1) & selected).sum() / (truth == 1).sum()
        precision = ((truth == 1) & selected).sum() / selected.sum()
        result += (recall - previous) * precision
        previous = recall
    return result


def test_ap_duplicate_recall_counterexample_and_random_ties():
    truth = np.array([0, 1, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0])
    score = np.array([0, 3, 2, 0, 3, 2, 1, 2, 0, 3, 0, 3])
    assert g._pr_points(truth, score)[2] == pytest.approx(.3601190476190476)
    rng = np.random.default_rng(731)
    for _ in range(200):
        truth, score = rng.integers(0, 2, 12), rng.integers(0, 4, 12)
        if len(set(truth)) == 2:
            assert g._pr_points(truth, score)[2] == pytest.approx(threshold_ap_oracle(truth, score), abs=1e-12)


def test_title_size_and_category_y_limits():
    _, (ax,) = figure(pd.DataFrame({"x": ["A", "B"], "y": [2, 8]}), chart_type="bar", x_field="x", y_fields=["y"],
                     title="Title", title_size=30, y_range=[0, 100])
    assert ax.title.get_fontsize() == 30
    np.testing.assert_allclose(ax.get_ylim(), [0, 100])


def test_panel_capacity_and_pixel_budget_fail_before_render():
    with pytest.raises(ValueError, match="最多支持 2"):
        g.ChartSpecModel(chart_type="multi", panel_layout="1x2", panels=[{"chart_type": "bar", "y_fields": ["y"]}] * 4)
    with pytest.raises(ValueError, match="总像素"):
        g.ChartSpecModel(chart_type="bar", y_fields=["y"], width_in=30, height_in=30, dpi=1200)
    with pytest.raises(ValueError):
        g.ChartSpecModel(chart_type="multi", panels=[{"chart_type": "scatter", "y_fields": ["y"]}])


@pytest.mark.parametrize("overrides", [{"palette": []}, {"axis_size": -1}, {"font_cn": '<script>'}])
def test_theme_overrides_cannot_bypass_token_validation(overrides):
    with pytest.raises(ValueError):
        g.ChartSpecModel(chart_type="bar", y_fields=["y"], theme_overrides=overrides)


def test_saved_classification_metadata_matches_visible_metric(auth):
    from tests.conftest import ok, run_jobs_until
    source = ok(auth.post("/api/v1/files/upload", files={"file": ("paired.csv", b"truth,score\n0,.1\n1,\n0,.2\n1,.8\n")}))
    created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": source["id"], "spec": {
        "chart_type": "roc", "x_field": "truth", "y_fields": ["score"], "dpi": 72,
    }}))
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "SUCCEEDED"
    metadata = job["result_data"]["render_metadata"]
    assert metadata["source_rows"] == 4 and metadata["valid_rows"] == 3
    assert metadata["classification_metrics"] == [{"group": None, "n": 3, "positives": 1, "negatives": 2, "positive_label": "1", "auc": 1.0}]


def test_multi_series_colors_match_shared_legend():
    _, axes = figure(pd.DataFrame({"x": ["P", "Q"], "A": [1, 2], "B": [2, 3], "C": [3, 4]}),
                     chart_type="multi", panel_layout="1x2", panels=[
                         {"chart_type": "bar", "x_field": "x", "y_fields": ["A", "B"]},
                         {"chart_type": "line", "x_field": "x", "y_fields": ["B", "C"]}])
    np.testing.assert_allclose(axes[0].patches[2].get_facecolor(), to_rgba(axes[1].lines[0].get_color()))


@pytest.mark.parametrize("kind", ["bar", "roc"])
def test_fixed_physical_size_four_formats_and_external_legend(kind):
    df = pd.DataFrame({"x": [0, 1, 0, 1], "y": [.1, .9, .2, .8]})
    output, _ = g.render_chart(df, g.ChartSpecModel(chart_type=kind, x_field="x", y_fields=["y"], legend_loc="below",
                                                   width_in=3.5, height_in=2.7, dpi=300))
    for fmt in ["png", "tiff"]:
        im = Image.open(io.BytesIO(output[fmt]))
        assert im.size == (1050, 810)
        assert im.info["dpi"][0] == pytest.approx(300, abs=.01)
    page = PdfReader(io.BytesIO(output["pdf"])).pages[0]
    assert float(page.mediabox.width) == pytest.approx(252, abs=.01)
    assert float(page.mediabox.height) == pytest.approx(194.4, abs=.01)
    svg = ET.fromstring(output["svg"])
    assert svg.attrib["viewBox"] == "0 0 252 194.4"


def test_matrix_and_colorbar_are_vectors_in_svg_and_pdf():
    output, _ = g.render_chart(pd.DataFrame({"a": [1., 2.], "b": [2., 3.]}),
                              g.ChartSpecModel(chart_type="heatmap", y_fields=["a", "b"]))
    assert b"<image" not in output["svg"]
    # PDF resource images are absent; the matrix is path geometry, not an image.
    assert len(PdfReader(io.BytesIO(output["pdf"])).pages[0].images) == 0


def test_failure_closes_allocated_figures():
    before = set(plt.get_fignums())
    for _ in range(3):
        with pytest.raises(ValidationError):
            g.render_chart(pd.DataFrame({"y": [1, 2]}), g.ChartSpecModel(chart_type="bar", y_fields=["MISSING"]))
    assert set(plt.get_fignums()) == before


def test_student_t_interval_and_survival_initial_state():
    assert g._error_value(np.array([1., 3.]), "ci95") == pytest.approx(12.706204736432095)
    _, (ax,) = figure(pd.DataFrame({"t": [1., 2., 3.], "e": [1, 0, 1]}), chart_type="survival", x_field="t", y_fields=["e"])
    assert ax.lines[0].get_xdata()[0] == 0
    assert ax.lines[0].get_ydata()[0] == 1
    for event in [[1, .9, 0], [1, np.nan, 0]]:
        with pytest.raises(ValidationError):
            figure(pd.DataFrame({"t": [1., 2., 3.], "e": event}), chart_type="survival", x_field="t", y_fields=["e"])


def test_late_partial_export_failure_retains_published_chart(auth, monkeypatch):
    from app.api.v1 import files
    from tests.conftest import ok, run_jobs_until
    source = ok(auth.post("/api/v1/files/upload", files={"file": ("atomic.csv", b"x,y\nA,1\nB,2\n")}))
    spec = {"chart_type": "bar", "x_field": "x", "y_fields": ["y"]}
    job = run_jobs_until(ok(auth.post("/api/v1/charts/generate", json={"source_file_id": source["id"], "spec": spec}))["job"]["id"])
    assert job["status"] == "SUCCEEDED"
    chart_id = job["result_data"]["chart_id"]
    before = ok(auth.get(f"/api/v1/charts/{chart_id}"))
    register = files.register_file
    count = 0
    def fail_on_third(*args, **kwargs):
        nonlocal count
        count += 1
        if count == 3:
            raise OSError("injected temporary storage failure")
        return register(*args, **kwargs)
    monkeypatch.setattr(files, "register_file", fail_on_third)
    job2 = run_jobs_until(ok(auth.put(f"/api/v1/charts/{chart_id}", json={"spec": {**spec, "theme_id": "mono"}}))["job"]["id"])
    assert job2["status"] == "FAILED"
    after = ok(auth.get(f"/api/v1/charts/{chart_id}"))
    assert after["theme_id"] == before["theme_id"]
    for fmt in ["svg", "png", "pdf", "tiff"]:
        assert after[f"{fmt}_file_id"] == before[f"{fmt}_file_id"]
        assert auth.get(f"/api/v1/files/{before[f'{fmt}_file_id']}/download").status_code == 200


def test_independent_panel_frames_and_axis_inheritance_are_real():
    main = pd.DataFrame({"x": [1., 2.], "value": [10., 20.]})
    other = pd.DataFrame({"time": [0., 1., 2.], "signal": [4., np.nan, 8.]})
    spec = g.ChartSpecModel(chart_type="multi", width_in=8, height_in=4, panel_layout="1x2",
                            x_label="Inherited X", y_label="Inherited Y", y_range=[0, 100], panels=[
        {"chart_type": "bar", "x_field": "x", "y_fields": ["value"]},
        {"chart_type": "line", "source_file_id": "owned-independent-file", "x_field": "time", "y_fields": ["signal"],
         "x_label": "Time (s)", "y_label": "Signal", "y_range": [], "x_range": [0, 3], "legend_show": False},
    ])
    fig, axes = g._build_figure(main, spec, g.resolve_theme("nature", {}), [], panel_frames=[main, other])
    assert [patch.get_height() for patch in axes[0].patches] == [10, 20]
    np.testing.assert_allclose(axes[1].lines[0].get_ydata(), [4, np.nan, 8], equal_nan=True)
    assert axes[0].get_xlabel() == "Inherited X" and axes[0].get_ylabel() == "Inherited Y"
    assert axes[1].get_xlabel() == "Time (s)" and axes[1].get_ylabel() == "Signal"
    np.testing.assert_allclose(axes[0].get_ylim(), [0, 100])
    assert axes[1].get_ylim()[1] < 100
    np.testing.assert_allclose(axes[1].get_xlim(), [0, 3])
    assert [label.get_text() for label in fig.legends[0].get_texts()] == ["value"]
    with pytest.raises(ValidationError, match="panel_frames"):
        g.render_chart(main, spec)


def test_shared_axes_allow_compatible_independent_sources_but_reject_units_and_domains():
    panels = [{"chart_type": "line", "source_file_id": name, "x_field": "x", "y_fields": ["y"], "y_label": "Value (V)"}
              for name in ["source-a", "source-b"]]
    spec = g.ChartSpecModel(chart_type="multi", share_axes=True, width_in=7.2, panels=panels)
    frame1 = pd.DataFrame({"x": [0, 1, 2], "y": [1, 2, 3]})
    frame2 = pd.DataFrame({"x": [0, 2, 4], "y": [4, 5, 6]})
    _, axes = g._build_figure(frame1, spec, g.resolve_theme("nature", {}), [], panel_frames=[frame1, frame2])
    assert axes[0].get_shared_x_axes().joined(axes[0], axes[1])
    with pytest.raises(ValueError, match="标签/单位"):
        g.ChartSpecModel(chart_type="multi", share_axes=True, panels=[panels[0], {**panels[1], "y_label": "Value (mV)"}])
    with pytest.raises(ValidationError, match="分类顺序/域"):
        g._build_figure(frame1, spec, g.resolve_theme("nature", {}), [], panel_frames=[
            pd.DataFrame({"x": ["A", "B"], "y": [1, 2]}), pd.DataFrame({"x": ["B", "A"], "y": [3, 4]})])


def test_cross_file_four_panel_api_roundtrip_and_exports(auth):
    from tests.conftest import ok, run_jobs_until
    base = ok(auth.post("/api/v1/files/upload", files={"file": ("panel-main.csv", b"x,value\n1,10\n2,20\n")}))
    line = ok(auth.post("/api/v1/files/upload", files={"file": ("panel-line.csv", b"time,signal\n0,4\n1,\n2,8\n")}))
    workbook = io.BytesIO()
    with pd.ExcelWriter(workbook, engine="openpyxl") as writer:
        pd.DataFrame({"unused": [999]}).to_excel(writer, sheet_name="First", index=False)
        pd.DataFrame({"sample": ["S1", "S2"], "m1": [1., 2.], "m2": [3., 4.]}).to_excel(writer, sheet_name="Matrix", index=False)
        pd.DataFrame({"x": [1., 2., 3.], "value": [2., 4., 8.]}).to_excel(writer, sheet_name="Points", index=False)
    book = ok(auth.post("/api/v1/files/upload", files={"file": ("panel-sheets.xlsx", workbook.getvalue())}))
    spec = {"chart_type": "multi", "chart_name": "Independent four panels", "width_in": 8, "height_in": 6, "dpi": 72,
            "panel_layout": "2x2", "legend_loc": "below", "panels": [
        {"chart_type": "bar", "x_field": "x", "y_fields": ["value"], "title": "Main"},
        {"chart_type": "line", "source_file_id": line["id"], "x_field": "time", "y_fields": ["signal"],
         "x_label": "Time (s)", "y_label": "Signal", "x_range": [0, 3], "y_range": [0, 10], "title": "Other CSV"},
        {"chart_type": "heatmap", "source_file_id": book["id"], "source_sheet": "Matrix", "x_field": "sample", "y_fields": ["m1", "m2"], "title": "Matrix"},
        {"chart_type": "scatter", "source_file_id": book["id"], "source_sheet": "Points", "x_field": "x", "y_fields": ["value"],
         "x_label": "Independent X", "y_label": "Independent Y", "legend_show": False, "title": "Points"},
    ]}
    created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": base["id"], "spec": spec}))
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "SUCCEEDED", job.get("error_message")
    result = job["result_data"]
    panels = result["render_metadata"]["panels"]
    assert [p["source_file_id"] for p in panels] == [base["id"], line["id"], book["id"], book["id"]]
    assert [p["source_sha256"] for p in panels] == [base["sha256"], line["sha256"], book["sha256"], book["sha256"]]
    assert [p["source_sheet"] for p in panels] == [None, None, "Matrix", "Points"]
    assert [p["source_rows"] for p in panels] == [2, 3, 2, 3]
    assert [p["valid_rows"] for p in panels] == [2, 2, 2, 3]
    assert result["render_metadata"]["valid_rows_total"] == 9
    restored = ok(auth.get("/api/v1/charts/" + result["chart_id"]))
    assert restored["render_metadata"]["panels"] == panels
    assert restored["chart_config"]["panels"][1]["source_file_id"] == line["id"]
    assert restored["chart_config"]["panels"][3]["legend_show"] is False
    for referenced in (base, line, book):
        assert auth.delete("/api/v1/files/" + referenced["id"]).status_code == 400
    for fmt in ("svg", "png", "pdf", "tiff"):
        exported = ok(auth.post(f"/api/v1/charts/{result['chart_id']}/export", json={"format": fmt}))
        downloaded = auth.get(exported["download_url"])
        assert downloaded.status_code == 200 and len(downloaded.content) > 1000
    updated = ok(auth.put(f"/api/v1/charts/{result['chart_id']}", json={"spec": spec}))
    assert run_jobs_until(updated["job"]["id"])["status"] == "SUCCEEDED"


def test_panel_source_owner_isolation_and_invalid_sheet(auth, other_client):
    from tests.conftest import ok, run_jobs_until
    own = ok(auth.post("/api/v1/files/upload", files={"file": ("main.csv", b"x,y\nA,1\nB,2\n")}))
    private = ok(other_client.post("/api/v1/files/upload", files={"file": ("private.csv", b"x,y\nA,99\nB,100\n")}))
    spec = {"chart_type": "multi", "panels": [{"chart_type": "bar", "x_field": "x", "y_fields": ["y"], "source_file_id": private["id"]}]}
    r = auth.post("/api/v1/charts/generate", json={"source_file_id": own["id"], "spec": spec})
    assert r.status_code == 403, r.text
    # Bad sheet references remain explicit failures rather than falling back to
    # another table. Whether rejected synchronously or by Worker, no publication.
    spec["panels"][0].update(source_file_id=own["id"], source_sheet="MISSING")
    r = auth.post("/api/v1/charts/generate", json={"source_file_id": own["id"], "spec": spec})
    if r.status_code == 200:
        job = run_jobs_until(ok(r)["job"]["id"])
        assert job["status"] == "FAILED" and "工作表不存在" in job["error_message"]
    else:
        assert r.status_code == 422


def test_panel_sheet_defaults_inherit_or_choose_independent_first_sheet(auth, monkeypatch):
    from tests.conftest import ok, run_jobs_until
    data = io.BytesIO()
    with pd.ExcelWriter(data, engine="openpyxl") as writer:
        pd.DataFrame({"x": ["A", "B"], "y": [1, 2]}).to_excel(writer, sheet_name="First", index=False)
        pd.DataFrame({"x": ["A", "B"], "y": [100, 200]}).to_excel(writer, sheet_name="Selected", index=False)
    source = ok(auth.post("/api/v1/files/upload", files={"file": ("panel-defaults.xlsx", data.getvalue())}))
    captured = []
    render = g.render_chart
    def inspect_frames(df, spec, custom_theme_config=None, *, panel_frames=None):
        captured.extend(frame["y"].tolist() for frame in panel_frames)
        return render(df, spec, custom_theme_config, panel_frames=panel_frames)
    monkeypatch.setattr(g, "render_chart", inspect_frames)
    spec = {"chart_type": "multi", "source_sheet": "Selected", "width_in": 7.2, "dpi": 72, "panels": [
        {"chart_type": "bar", "x_field": "x", "y_fields": ["y"]},
        {"chart_type": "bar", "x_field": "x", "y_fields": ["y"], "source_file_id": source["id"]},
    ]}
    created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": source["id"], "spec": spec}))
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "SUCCEEDED", job.get("error_message")
    assert captured == [[100, 200], [1, 2]]
    assert [p["source_sheet"] for p in job["result_data"]["render_metadata"]["panels"]] == ["Selected", "First"]


def test_significance_selected_series_and_adjustment_are_reflected_in_annotation():
    frame = pd.DataFrame({"group": ["A"] * 4 + ["B"] * 4 + ["C"] * 4,
                          "ignored": [1., 2., 3., 4.] * 3,
                          "chosen": [1., 2., 3., 4., 5., 6., 7., 8., 8., 9., 10., 11.]})
    spec = g.ChartSpecModel(chart_type="bar", x_field="group", y_fields=["ignored", "chosen"],
                            significance_y_field="chosen", p_adjust="bonferroni", sig_style="value", significance_pairs=[
        {"group1": "A", "group2": "B"}, {"group1": "A", "group2": "C"}])
    results = g._significance_results(frame, spec, [])
    assert len(results) == 2
    assert results[0]["p_raw"] == pytest.approx(.004659214943993928)
    for result in results:
        assert result["y_field"] == "chosen" and result["n1"] == 4 and result["n2"] == 4
        assert result["p_adjusted"] == pytest.approx(min(1., 2 * result["p_raw"]))
    _, (ax,) = g._build_figure(frame, spec, g.resolve_theme("nature", {}), [])
    assert [text.get_text() for text in ax.texts] == [f"p_adj={result['p_adjusted']:.3g}" for result in results]


def test_failed_job_or_reclaimed_lease_cannot_publish(auth, monkeypatch):
    from sqlalchemy import func, select
    from app.infrastructure.database.session import SessionLocal
    from app.models import ChartSpec, File, Job
    from tests.conftest import ok
    source = ok(auth.post("/api/v1/files/upload", files={"file": ("fenced.csv", b"x,y\nA,1\nB,2\n")}))
    with SessionLocal() as db:
        owner = db.get(File, source["id"]).owner_id
        spec = {"chart_type": "bar", "x_field": "x", "y_fields": ["y"], "dpi": 72}
        job = Job(user_id=owner, job_type="chart_generate", status="RUNNING", input_data={
            "source_file_id": source["id"], "spec": spec, "_worker_lease": {"started_at": "old-lease"}})
        db.add(job); db.commit()
        baseline_files = db.scalar(select(func.count()).select_from(File))
        baseline_charts = db.scalar(select(func.count()).select_from(ChartSpec))
        with SessionLocal() as other:
            old = other.get(Job, job.id); old.status = "FAILED"; other.commit()
        with pytest.raises(ValidationError, match="过期或中断"):
            g.generate_chart_job(db, job)
        db.rollback()
        with SessionLocal() as other:
            current = other.get(Job, job.id); current.status = "RUNNING"; other.commit()
        db.refresh(job)
        render = g.render_chart
        def reclaimed_during_render(*args, **kwargs):
            output = render(*args, **kwargs)
            with SessionLocal() as other:
                current = other.get(Job, job.id)
                current.input_data = {**current.input_data, "_worker_lease": {"started_at": "new-lease"}}
                other.commit()
            return output
        monkeypatch.setattr(g, "render_chart", reclaimed_during_render)
        with pytest.raises(ValidationError, match="过期或中断"):
            g.generate_chart_job(db, job)
        db.rollback()
        assert db.scalar(select(func.count()).select_from(File)) == baseline_files
        assert db.scalar(select(func.count()).select_from(ChartSpec)) == baseline_charts
        db.refresh(job)
        assert job.status == "RUNNING" and job.input_data["_worker_lease"]["started_at"] == "new-lease"


def test_retired_chart_outputs_are_journaled_until_cleanup(auth, monkeypatch):
    import json
    from app.infrastructure.database.session import SessionLocal
    from app.infrastructure.storage import batch, local as storage
    from app.models import File
    from tests.conftest import ok, run_jobs_until
    source = ok(auth.post("/api/v1/files/upload", files={"file": ("retire.csv", b"x,y\nA,1\nB,2\n")}))
    spec = {"chart_type": "bar", "x_field": "x", "y_fields": ["y"], "dpi": 72}
    created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": source["id"], "spec": spec}))
    first = run_jobs_until(created["job"]["id"])
    assert first["status"] == "SUCCEEDED"
    with SessionLocal() as db:
        old_keys = {db.get(File, first["result_data"][f"{fmt}_file_id"]).storage_key for fmt in ("svg", "png", "pdf", "tiff")}
    remove, cleanup = storage.delete_key, batch._cleanup_journal
    captured = []
    def defer_old_removal(key):
        if key in old_keys:
            raise OSError("simulated interrupted old-file removal")
        return remove(key)
    def inspect_cleanup(journal, *args, **kwargs):
        if journal.exists():
            captured.append(set(json.loads(journal.read_text(encoding="utf-8"))["keys"]))
        return cleanup(journal, *args, **kwargs)
    monkeypatch.setattr(storage, "delete_key", defer_old_removal)
    monkeypatch.setattr(batch, "_cleanup_journal", inspect_cleanup)
    updated = ok(auth.put(f"/api/v1/charts/{first['result_data']['chart_id']}", json={"spec": {**spec, "theme_id": "mono"}}))
    job = run_jobs_until(updated["job"]["id"])
    assert job["status"] == "SUCCEEDED"
    assert captured and old_keys <= captured[-1]
    assert all(not (storage.settings.storage_path / key).exists() for key in old_keys)
    for fmt in ("svg", "png", "pdf", "tiff"):
        assert auth.get(f"/api/v1/files/{job['result_data'][f'{fmt}_file_id']}/download").status_code == 200
