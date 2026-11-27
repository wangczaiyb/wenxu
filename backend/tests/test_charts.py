from tests.conftest import SAMPLES, ok, run_jobs_until, upload

SPECS = [
    ("月度能耗", {"chart_type": "bar", "x_field": "月份", "y_fields": ["教学楼", "宿舍区", "实验楼"], "error_bars": True, "bar_labels": True}),
    ("时序对比", {"chart_type": "line", "x_field": "日期", "y_fields": ["实测能耗", "预测能耗"]}),
    ("温度散点", {"chart_type": "scatter", "x_field": "温度", "y_fields": ["能耗"], "group_field": "建筑类型"}),
    ("分组实验", {"chart_type": "box", "y_fields": ["测量值"], "group_field": "组别"}),
    ("指标矩阵", {"chart_type": "heatmap", "x_field": "样本", "y_fields": ["指标A", "指标B", "指标C", "指标D", "指标E", "指标F"]}),
]


def test_data_profile(auth):
    f = upload(auth, SAMPLES / "experiment_data.xlsx")
    prof = ok(auth.post("/api/v1/charts/data/profile", json={"file_id": f["id"], "sheet": "月度能耗"}))
    assert prof["row_count"] == 12
    assert prof["col_count"] == 4
    assert prof["total_missing"] == 1
    assert len(prof["sheet_names"]) == 8
    assert prof["numeric_stats"]["教学楼"]["count"] == 12
    assert prof["correlation"] is not None
    assert len(prof["preview_rows"]) <= 50
    csv_f = upload(auth, SAMPLES / "energy_bar.csv")
    csv_prof = ok(auth.post("/api/v1/charts/data/profile", json={"file_id": csv_f["id"]}))
    assert csv_prof["row_count"] == 12


def test_five_charts_generate(auth):
    f = upload(auth, SAMPLES / "experiment_data.xlsx")
    for sheet, sp in SPECS:
        spec = dict(chart_name=f"测试{sp['chart_type']}", title=f"科研图表 {sp['chart_type']}", source_sheet=sheet, **sp)
        created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": spec}))
        job = run_jobs_until(created["job"]["id"])
        assert job["status"] == "SUCCEEDED", f"{sp['chart_type']}: {job['error_message']}"
        res = job["result_data"]
        svg = auth.get(f"/api/v1/files/{res['svg_file_id']}/download")
        png = auth.get(f"/api/v1/files/{res['png_file_id']}/download")
        assert svg.status_code == 200 and b"<svg" in svg.content[:300]
        assert png.status_code == 200 and png.content[:8] == b"\x89PNG\r\n\x1a\n"
        assert len(png.content) > 10000


def test_theme_change_and_edit(auth):
    f = upload(auth, SAMPLES / "experiment_data.xlsx")
    spec = dict(chart_name="主题测试", chart_type="bar", source_sheet="月度能耗", x_field="月份", y_fields=["教学楼"], theme_id="sci_blue", title="主题对比")
    created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": spec}))
    job = run_jobs_until(created["job"]["id"])
    chart_id = job["result_data"]["chart_id"]
    png1 = auth.get(f"/api/v1/files/{job['result_data']['png_file_id']}/download").content

    saved = ok(auth.get(f"/api/v1/charts/{chart_id}"))
    assert saved["chart_config"]["theme_id"] == "sci_blue"
    new_spec = dict(saved["chart_config"], theme_id="mono", dpi=150)
    updated = ok(auth.put(f"/api/v1/charts/{chart_id}", json={"spec": new_spec}))
    job2 = run_jobs_until(updated["job"]["id"])
    assert job2["status"] == "SUCCEEDED"
    png2 = auth.get(f"/api/v1/files/{job2['result_data']['png_file_id']}/download").content
    assert png1 != png2
    restored = ok(auth.get(f"/api/v1/charts/{chart_id}"))
    assert restored["chart_config"]["theme_id"] == "mono"
    assert restored["source_file_id"] == f["id"]


def test_export_endpoint(auth):
    f = upload(auth, SAMPLES / "energy_bar.csv")
    spec = dict(chart_name="导出测试", chart_type="bar", x_field="月份", y_fields=["教学楼"])
    created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": spec}))
    job = run_jobs_until(created["job"]["id"])
    chart_id = job["result_data"]["chart_id"]
    for fmt in ("svg", "png", "pdf", "tiff"):
        exp = ok(auth.post(f"/api/v1/charts/{chart_id}/export", json={"format": fmt}))
        r = auth.get(exp["download_url"])
        assert r.status_code == 200 and len(r.content) > 1000
        if fmt == "svg":
            assert r.content.startswith(b"<svg") or b"<svg" in r.content[:400]
        elif fmt == "png":
            assert r.content.startswith(bytes.fromhex("89504e470d0a1a0a"))
        elif fmt == "pdf":
            assert r.content.startswith(b"%PDF")
        else:
            assert r.content.startswith(b"II") or r.content.startswith(b"MM")


def test_invalid_spec_rejected(auth):
    f = upload(auth, SAMPLES / "energy_bar.csv")
    r = auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": {"chart_type": "pie", "y_fields": ["教学楼"]}})
    assert r.status_code == 422
    r = auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": {"chart_type": "bar", "y_fields": ["不存在字段"]}})
    created = ok(r)
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "FAILED"
    assert "不存在字段" in job["error_message"]


def test_missing_values_handled(auth):
    f = upload(auth, SAMPLES / "experiment_data.xlsx")
    spec = dict(chart_name="缺失值", chart_type="bar", source_sheet="月度能耗", x_field="月份", y_fields=["宿舍区"])
    created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": spec}))
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "SUCCEEDED"
    assert any("缺失" in w for w in job["result_data"]["warnings"])


def test_themes_listed(auth):
    themes = ok(auth.get("/api/v1/charts/themes"))
    assert len(themes) >= 6
    ids = {t["id"] for t in themes}
    assert {"nature", "biomedical", "cs", "engineering", "mono", "colorblind"} <= ids
    assert {"sci_blue", "bio_soft", "business"} <= ids  # legacy ids stay available


STAT_SPECS = [
    ("violin", "分组实验", {"y_fields": ["测量值"], "group_field": "组别"}),
    ("errorbar", "分组实验", {"x_field": "组别", "y_fields": ["测量值"], "error_type": "sem", "data_labels": True}),
    ("correlation", "月度能耗", {"y_fields": ["教学楼", "宿舍区", "实验楼"]}),
    ("roc", "分类评估", {"x_field": "真值", "y_fields": ["预测概率"], "group_field": "模型"}),
    ("pr", "分类评估", {"x_field": "真值", "y_fields": ["预测概率"]}),
    ("confusion", "混淆矩阵", {"x_field": "真实类别", "y_fields": ["预测类别"]}),
    ("survival", "生存分析", {"x_field": "时间", "y_fields": ["事件"], "group_field": "分组"}),
]


def test_statistical_charts_generate(auth):
    f = upload(auth, SAMPLES / "experiment_data.xlsx")
    for chart_type, sheet, extra in STAT_SPECS:
        spec = dict(chart_name=f"统计{chart_type}", chart_type=chart_type, source_sheet=sheet,
                    theme_id="nature", width_in=3.5, height_in=2.7, **extra)
        created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": spec}))
        job = run_jobs_until(created["job"]["id"])
        assert job["status"] == "SUCCEEDED", f"{chart_type}: {job['error_message']}"
        res = job["result_data"]
        for fmt, fid_key in (("svg", "svg_file_id"), ("pdf", "pdf_file_id"), ("png", "png_file_id"), ("tiff", "tiff_file_id")):
            r = auth.get(f"/api/v1/files/{res[fid_key]}/download")
            assert r.status_code == 200 and len(r.content) > 500, f"{chart_type}:{fmt}"


def test_multi_panel_and_controls(auth):
    f = upload(auth, SAMPLES / "experiment_data.xlsx")
    spec = dict(
        chart_name="多面板", chart_type="multi", source_sheet="月度能耗",
        theme_id="cs", width_in=7.2, height_in=5.0, panel_layout="2x2", title="多面板组合图",
        x_label="月份", legend_loc="below", legend_ncol=3,
        panel_layout_note="", panels=[
            {"chart_type": "bar", "x_field": "月份", "y_fields": ["教学楼"], "title": "能耗"},
            {"chart_type": "violin", "y_fields": ["教学楼", "宿舍区", "实验楼"], "title": "分布"},
            {"chart_type": "line", "x_field": "月份", "y_fields": ["宿舍区"], "title": "趋势"},
            {"chart_type": "correlation", "y_fields": ["教学楼", "宿舍区", "实验楼"], "title": "相关性"},
        ],
    )
    created = ok(auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": spec}))
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    res = job["result_data"]
    svg = auth.get(f"/api/v1/files/{res['svg_file_id']}/download").content
    assert b"<svg" in svg[:300]
    assert len(svg) > 20000
    invalid = dict(spec, panels=[])
    r = auth.post("/api/v1/charts/generate", json={"source_file_id": f["id"], "spec": invalid})
    assert r.status_code == 422