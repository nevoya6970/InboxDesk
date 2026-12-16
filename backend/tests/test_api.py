import pytest

EML = (
    "From: Ion Popescu <ion@example.com>\r\n"
    "Subject: =?utf-8?q?Parol=C4=83_expirat=C4=83?=\r\n"
    "Date: Mon, 07 Dec 2026 10:00:00 +0200\r\n"
    "Content-Type: text/plain; charset=utf-8\r\n\r\n"
    "Bună ziua, nu mă pot loga, parola a expirat.\r\n"
).encode("utf-8")


@pytest.mark.parametrize("method,path", [
    ("get", "/api/months"),
    ("get", "/api/dashboard/sumar"),
    ("get", "/api/dashboard/reports"),
    ("get", "/api/config/categories"),
    ("get", "/api/mail/status"),
    ("get", "/api/export/pdf?month=toate"),
    ("post", "/api/upload"),
])
def test_endpoints_require_login(client, method, path):
    r = getattr(client, method)(path)
    assert r.status_code == 401


def test_technician_cannot_upload(client, tech_headers):
    r = client.post("/api/upload", headers=tech_headers, files=[("files", ("a.eml", EML, "message/rfc822"))])
    assert r.status_code == 403


def test_upload_classify_and_report(client, admin_headers):
    r = client.post("/api/upload", headers=admin_headers, files=[("files", ("a.eml", EML, "message/rfc822"))])
    assert r.status_code == 200, r.text
    assert r.json()["new"] == 1

    reports = client.get("/api/dashboard/reports?month=2026-12", headers=admin_headers).json()["reports"]
    assert reports[0]["subject"] == "Parolă expirată"
    assert reports[0]["category_name"] == "Password expired"


def test_ignored_sender_not_stored(client, admin_headers):
    eml = EML.replace(b"ion@example.com", b"postmaster@example.com")
    r = client.post("/api/upload", headers=admin_headers, files=[("files", ("b.eml", eml, "message/rfc822"))])
    assert r.json()["new"] == 0


def test_pdf_export_with_diacritics(client, tech_headers):
    r = client.get("/api/export/pdf?month=toate", headers=tech_headers)
    assert r.status_code == 200
    assert r.content.startswith(b"%PDF")


def test_cors_does_not_allow_credentials(client):
    r = client.get("/api/months", headers={"Origin": "https://other.example"})
    assert r.headers.get("access-control-allow-credentials") is None


def test_pdf_export_without_unicode_font(client, tech_headers, monkeypatch):
    from app.services import pdf_export
    monkeypatch.setattr(pdf_export, "FONT_CANDIDATES", [])
    r = client.get("/api/export/pdf?month=toate", headers=tech_headers)
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
