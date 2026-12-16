import os
import tempfile

import pytest

# Configure the app before it is imported: throwaway database, test-only accounts, no mailbox.
_tmp = tempfile.mkdtemp(prefix="inboxdesk-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["AUTH_SECRET"] = "test-secret"
os.environ["ADMIN_PASSWORD"] = "admin-test-pass"
os.environ["TECH_PASSWORD"] = "tech-test-pass"
os.environ["IT_STAFF"] = "jane.doe@example.com:Jane Doe"
os.environ["IGNORED_SENDERS"] = "postmaster@example.com"
for key in ("MS_TENANT_ID", "MS_CLIENT_ID", "MS_CLIENT_SECRET", "MS_KEY_PATH", "MS_CERT_PATH", "MAILBOX_USER"):
    os.environ.pop(key, None)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def _login(client, username, password):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="session")
def admin_headers(client):
    return _login(client, "admin", "admin-test-pass")


@pytest.fixture(scope="session")
def tech_headers(client):
    return _login(client, "tehnician", "tech-test-pass")
