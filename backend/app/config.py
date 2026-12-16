"""Deployment-specific settings, read from environment variables.

Nothing organisation-specific (passwords, staff names, e-mail addresses) lives in the code:
set these in `.env` (see `.env.example` in the repository root).
"""
import os


def _split(value: str, sep: str = ",") -> list[str]:
    return [p.strip() for p in (value or "").split(sep) if p.strip()]


def ignored_senders() -> list[str]:
    """Sender addresses (or substrings) whose mail is never stored, e.g. postmaster / report robots.

    IGNORED_SENDERS=postmaster@example.com,reports@example.com
    """
    return [s.lower() for s in _split(os.getenv("IGNORED_SENDERS", ""))]


def it_staff() -> dict[str, str]:
    """IT technicians whose replies mark a ticket as handled: {lowercase e-mail: display name}.

    IT_STAFF=jane.doe@example.com:Jane Doe;john.roe@example.com:John Roe
    """
    staff: dict[str, str] = {}
    for entry in _split(os.getenv("IT_STAFF", ""), ";"):
        addr, _, name = entry.partition(":")
        addr = addr.strip().lower()
        if addr:
            staff[addr] = name.strip() or addr
    return staff


def cors_origins() -> list[str]:
    """Origins allowed to call the API from a browser. Default "*" (auth uses a bearer header, not cookies)."""
    return _split(os.getenv("CORS_ORIGINS", "*"))
