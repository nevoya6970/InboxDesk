from app.database import SessionLocal, create_tables
from app.models import Category

# Order matters: the first category whose keyword matches wins.
# "Other" has no keywords on purpose - it is only assigned manually.
DEFAULT_CATEGORIES = [
    ("Password expired", "parola, password, expirat, expired, expirare, resetare, reset password, cont blocat, account locked, locked out, nu ma pot loga, login failed"),
    ("VPN problems", "vpn, forticlient, anyconnect, openvpn, globalprotect, acces remote, remote access, conexiune securizata"),
    ("Hardware support", "hardware, imprimanta, printer, toner, monitor, tastatura, keyboard, mouse, laptop, calculator, ecran, display, hdd, ssd, docking, camera, headset, casti, cablu, adaptor, incarcator, baterie, nu porneste"),
    ("Software support", "software, instalare, install, aplicatie, application, office, outlook, excel, microsoft word, teams, windows, update, actualizare, licenta, license, eroare, error, crash, nu raspunde, program"),
    ("Other", ""),
]


def run_seed(db):
    """Create the default categories on a fresh database. Companies and locations are
    organisation-specific: add them through the API (/api/config/companies, /locations)."""
    if db.query(Category).first():
        return
    db.add_all([Category(name=n, keywords=k) for n, k in DEFAULT_CATEGORIES])
    db.commit()
    print("Seeded default categories.")


if __name__ == "__main__":
    create_tables()
    db = SessionLocal()
    try:
        run_seed(db)
    finally:
        db.close()
