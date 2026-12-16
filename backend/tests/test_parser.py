from types import SimpleNamespace

from app.services.email_parser import classify_email, extract_firma_loc, parse_eml

CATS = [
    SimpleNamespace(id=1, keywords="parola, password, expirat"),
    SimpleNamespace(id=2, keywords="vpn, forticlient"),
    SimpleNamespace(id=3, keywords=""),
]


def test_classify_ignores_diacritics_and_case():
    assert classify_email("Parolă EXPIRATĂ", "", CATS) == 1


def test_classify_first_match_wins():
    assert classify_email("VPN", "and my password", CATS) == 1


def test_classify_no_match():
    assert classify_email("Hello", "nothing relevant", CATS) is None


def test_extract_firma_loc_whole_words():
    companies = [SimpleNamespace(code="SRL")]
    locations = [SimpleNamespace(code="B"), SimpleNamespace(code="TM")]
    assert extract_firma_loc("Problema TM", "firma SRL", companies, locations) == ("SRL", "TM")
    # "B" inside a word must not match
    assert extract_firma_loc("Bună ziua", "", companies, locations) == ("", "")


def test_parse_eml_plain_text():
    raw = (
        "From: Ion Popescu <ion@example.com>\r\n"
        "Subject: =?utf-8?q?Parol=C4=83?=\r\n"
        "Date: Mon, 07 Dec 2026 10:00:00 +0200\r\n"
        "Content-Type: text/plain; charset=utf-8\r\n\r\n"
        "Nu mă pot loga.\r\n"
    ).encode("utf-8")
    parsed = parse_eml(raw)
    assert parsed["subject"] == "Parolă"
    assert "ion@example.com" in parsed["sender"]
    assert "Nu mă pot loga" in parsed["body"]
