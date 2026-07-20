from io import BytesIO
from app import db
from app.models import Matter, Document, Task

def test_public_and_health(client):
    assert client.get("/").status_code == 200
    assert client.get("/services").status_code == 200
    assert client.get("/privacy").status_code == 200
    assert client.get("/healthz").json["status"] == "ok"

def test_protected_redirect(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/auth/login" in response.location

def test_login_logout_and_bad_password(client, login):
    bad = client.post("/auth/login", data={"email":"admin@liran.law","password":"bad"}, follow_redirects=True)
    assert "帳號或密碼不正確" in bad.get_data(as_text=True)
    assert "儀表板" in login().get_data(as_text=True)
    assert client.post("/auth/logout").status_code == 302

def test_main_pages_render(client, login):
    login()
    paths = ["/dashboard","/matters","/intake","/documents","/ai-classification","/tasks","/calendar","/contacts","/drafting","/knowledge","/evidence","/team","/reports","/notifications","/profile","/settings","/users","/audit"]
    for path in paths:
        response = client.get(path)
        assert response.status_code == 200, path

def test_matter_crud_and_search(app, client, login):
    login()
    response = client.post("/matters/new", data={"code":"TEST100","name":"授權契約爭議","case_type":"民事","stage":"新進案","status":"active","priority":"high"}, follow_redirects=True)
    assert "授權契約爭議" in response.get_data(as_text=True)
    with app.app_context(): mid = Matter.query.filter_by(code="TEST100").one().id
    response = client.post(f"/matters/{mid}/edit", data={"name":"授權契約爭議更新","case_type":"民事","stage":"訴訟準備","status":"active","priority":"normal","next_action":"準備附件","summary":"測試摘要"}, follow_redirects=True)
    assert "案件已更新" in response.get_data(as_text=True)
    assert "TEST100" in client.get("/matters?q=TEST100").get_data(as_text=True)
    client.post(f"/matters/{mid}/delete")
    with app.app_context(): assert db.session.get(Matter,mid).deleted is True

def test_document_upload_confirm_download_and_soft_delete(app, client, login):
    login()
    with app.app_context(): mid = Matter.query.filter_by(code="KZY001").one().id
    response = client.post("/documents", data={"matter_id":str(mid),"file":(BytesIO(b"safe-pdf-demo"),"court_notice.pdf")}, content_type="multipart/form-data", follow_redirects=True)
    assert "等待人工確認" in response.get_data(as_text=True)
    with app.app_context(): did = Document.query.filter_by(name="court_notice.pdf").one().id
    assert client.get(f"/documents/{did}/download").data == b"safe-pdf-demo"
    client.post(f"/documents/{did}/confirm", data={"category":"法院來文"})
    with app.app_context(): assert db.session.get(Document,did).category == "法院來文"
    client.post(f"/documents/{did}/delete")
    with app.app_context(): assert db.session.get(Document,did).deleted is True

def test_intake_human_review(app, client, login):
    login()
    response = client.post("/intake", data={"source":"紙本掃描","files":[(BytesIO(b"page-one"),"evidence01.jpg"),(BytesIO(b"page-two"),"evidence02.jpg")]}, content_type="multipart/form-data", follow_redirects=True)
    assert "批次覆核工作區" in response.get_data(as_text=True)
    with app.app_context():
        from app.models import IntakeBatch
        batch=IntakeBatch.query.one(); page=batch.pages[0]; bid=batch.id; pid=page.id; mid=Matter.query.filter_by(code="KZY001").one().id
    client.post(f"/intake/{bid}/file", data={"page_id":pid,"matter_id":mid,"category":"證據文件"})
    with app.app_context():
        from app.models import IntakePage
        assert db.session.get(IntakePage,pid).document.category == "證據文件"

def test_role_acl_and_manager_action(app, client, login):
    login("assistant@liran.law")
    with app.app_context(): mid = Matter.query.filter_by(code="KZY001").one().id
    assert client.get(f"/matters/{mid}").status_code == 200
    assert client.post(f"/matters/{mid}/delete").status_code == 403
    assert client.get("/users").status_code == 403

def test_task_api_and_errors(app, client, login):
    login()
    with app.app_context(): mid = Matter.query.first().id
    client.post("/tasks", data={"matter_id":mid,"title":"API 測試任務","priority":"normal"})
    with app.app_context(): assert Task.query.filter_by(title="API 測試任務").count() == 1
    assert client.get("/api/matters").json["items"]
    assert client.post("/api/assistant", json={"question":"KZY001 下一步"}).json["provider"] == "mock"
    assert client.get("/missing-page").status_code == 404

def test_upload_rejects_extension(app, client, login):
    login()
    with app.app_context(): mid = Matter.query.first().id
    response = client.post("/documents", data={"matter_id":mid,"file":(BytesIO(b"bad"),"payload.exe")}, content_type="multipart/form-data", follow_redirects=True)
    assert "不支援此檔案格式" in response.get_data(as_text=True)
