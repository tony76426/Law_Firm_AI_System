import pytest
from app import create_app, db
from config import TestConfig

@pytest.fixture()
def app(tmp_path):
    class C(TestConfig):
        UPLOAD_FOLDER = str(tmp_path / "uploads")
        AUTO_INIT_DB = True
    app = create_app(C)
    yield app
    with app.app_context():
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

@pytest.fixture()
def login(client):
    def do(email="admin@liran.law", password="LiranDemo2026!"):
        return client.post("/auth/login", data={"email": email, "password": password}, follow_redirects=True)
    return do
