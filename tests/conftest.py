import pytest
from app import create_app

@pytest.fixture
def app(tmp_path):
    db = tmp_path / "test.db"
    uploads = tmp_path / "uploads"
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key-that-is-long-enough",
        "DATABASE": str(db),
        "UPLOAD_FOLDER": str(uploads),
        "WTF_CSRF_ENABLED": False,
    })
    yield app

@pytest.fixture
def client(app):
    return app.test_client()

def csrf(client):
    client.get("/")  # initialize the session CSRF token
    with client.session_transaction() as sess:
        return sess.get("csrf_token")
