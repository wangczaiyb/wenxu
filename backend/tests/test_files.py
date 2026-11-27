import io

from tests.conftest import SAMPLES, ok, upload


def test_upload_docx_csv_xlsx(auth):
    for name in ("thesis_messy.docx", "energy_bar.csv", "experiment_data.xlsx"):
        f = upload(auth, SAMPLES / name)
        assert f["file_size"] > 0
        assert f["sha256"]
        r = auth.get(f"/api/v1/files/{f['id']}/download")
        assert r.status_code == 200
        assert len(r.content) == f["file_size"]
        assert "attachment" in r.headers["content-disposition"]


def test_reject_fake_docx(auth):
    r = auth.post("/api/v1/files/upload", files={"file": ("fake.docx", io.BytesIO(b"this is not a zip"))})
    assert r.status_code == 422


def test_reject_wrong_extension(auth):
    r = auth.post("/api/v1/files/upload", files={"file": ("evil.exe", io.BytesIO(b"MZ"))})
    assert r.status_code == 422


def test_reject_docx_without_document_xml(auth):
    buf = io.BytesIO()
    import zipfile

    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("hello.txt", "hi")
    r = auth.post("/api/v1/files/upload", files={"file": ("empty.docx", io.BytesIO(buf.getvalue()))})
    assert r.status_code == 422


def test_reject_oversize(auth, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "max_upload_size_mb", 0)
    r = auth.post("/api/v1/files/upload", files={"file": ("big.csv", io.BytesIO(b"a,b\n1,2\n"))})
    assert r.status_code == 422


def test_file_isolation(auth, other_client):
    f = upload(auth, SAMPLES / "energy_bar.csv")
    assert other_client.get(f"/api/v1/files/{f['id']}").status_code == 403
    assert other_client.get(f"/api/v1/files/{f['id']}/download").status_code == 403
    assert other_client.delete(f"/api/v1/files/{f['id']}").status_code == 403


def test_file_delete(auth):
    f = upload(auth, SAMPLES / "energy_bar.csv")
    ok(auth.delete(f"/api/v1/files/{f['id']}"))
    assert auth.get(f"/api/v1/files/{f['id']}").status_code == 404


def test_original_not_overwritten(auth):
    f1 = upload(auth, SAMPLES / "thesis_messy.docx")
    f2 = upload(auth, SAMPLES / "thesis_messy.docx")
    assert f1["id"] != f2["id"]
    assert f1["sha256"] == f2["sha256"]
    r1 = auth.get(f"/api/v1/files/{f1['id']}/download")
    r2 = auth.get(f"/api/v1/files/{f2['id']}/download")
    assert r1.content == r2.content