from app.auth import create_token, verify_token


def test_token_roundtrip():
    payload = verify_token(create_token("admin", "admin"))
    assert payload["sub"] == "admin" and payload["role"] == "admin"


def test_tampered_token_rejected():
    token = create_token("tehnician", "tehnician")
    body, sig = token.split(".")
    assert verify_token(body + "." + "0" * len(sig)) is None
    assert verify_token("garbage") is None


def test_wrong_password(client):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "nope"})
    assert r.status_code == 401
