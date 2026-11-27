from tests.conftest import ok


def test_project_crud(auth):
    p = ok(auth.post("/api/v1/projects", json={"name": "毕业论文项目", "project_type": "thesis", "description": "测试"}))
    assert p["name"] == "毕业论文项目"
    listed = ok(auth.get("/api/v1/projects"))
    assert any(x["id"] == p["id"] for x in listed)
    detail = ok(auth.get(f"/api/v1/projects/{p['id']}"))
    assert detail["project"]["id"] == p["id"]
    updated = ok(auth.patch(f"/api/v1/projects/{p['id']}", json={"name": " renamed", "status": "archived"}))
    assert updated["status"] == "archived"
    ok(auth.delete(f"/api/v1/projects/{p['id']}"))
    assert auth.get(f"/api/v1/projects/{p['id']}").status_code == 404


def test_project_search_filter(auth):
    ok(auth.post("/api/v1/projects", json={"name": " searchable-alpha", "project_type": "thesis"}))
    ok(auth.post("/api/v1/projects", json={"name": "searchable-beta", "project_type": "report"}))
    found = ok(auth.get("/api/v1/projects", params={"q": "searchable"}))
    assert len(found) >= 2
    filtered = ok(auth.get("/api/v1/projects", params={"project_type": "report", "q": "searchable"}))
    assert all(x["project_type"] == "report" for x in filtered)


def test_project_isolation(auth, other_client):
    p = ok(auth.post("/api/v1/projects", json={"name": "私有项目"}))
    assert other_client.get(f"/api/v1/projects/{p['id']}").status_code == 403
    assert other_client.patch(f"/api/v1/projects/{p['id']}", json={"name": "hack"}).status_code == 403
    assert other_client.delete(f"/api/v1/projects/{p['id']}").status_code == 403
    other_list = ok(other_client.get("/api/v1/projects"))
    assert all(x["id"] != p["id"] for x in other_list)