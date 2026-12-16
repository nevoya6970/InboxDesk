from app.services.mail_sync import _detect_it_technician, _is_ignored_sender


def test_detects_staff_by_address():
    assert _detect_it_technician({"address": "Jane.Doe@example.com"}) == "Jane Doe"


def test_detects_staff_by_display_name():
    assert _detect_it_technician({"name": "Doe Jane"}, "") == "Jane Doe"


def test_unknown_sender_is_not_staff():
    assert _detect_it_technician({"address": "someone@example.com", "name": "Someone"}) is None


def test_ignored_sender():
    assert _is_ignored_sender({"address": "postmaster@example.com"})
    assert not _is_ignored_sender({"address": "user@example.com"})
