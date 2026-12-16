from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
import logging
from sqlalchemy import text
from app.database import create_tables, get_db, SessionLocal, engine
from app import models
from app.auth import get_current_user
from app.config import cors_origins
from app.routers import config, upload, dashboard, export, mail, auth
from app.services import mail_sync
from seed import run_seed

from sqlalchemy import inspect

log = logging.getLogger("mail_sync")


def _sync_job():
    db = SessionLocal()
    try:
        mail_sync.run_sync(db)
    finally:
        db.close()


async def _poll_mailbox(interval_minutes: int):
    await asyncio.sleep(10)  # let the app finish starting
    while True:
        try:
            await asyncio.to_thread(_sync_job)
        except Exception:
            log.exception("Mailbox poll crashed")
        await asyncio.sleep(interval_minutes * 60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    inspector = inspect(engine)
    
    # Migrations
    columns = [c['name'] for c in inspector.get_columns("raw_emails")] if inspector.has_table("raw_emails") else []
    
    with engine.begin() as conn:
        if "category_id" not in columns and inspector.has_table("raw_emails"):
            # Old schema, just drop to recreate later
            conn.execute(text("DROP TABLE raw_emails"))
        else:
            if "assignee" not in columns and inspector.has_table("raw_emails"):
                conn.execute(text("ALTER TABLE raw_emails ADD COLUMN assignee VARCHAR(200)"))
            if "conversation_id" not in columns and inspector.has_table("raw_emails"):
                conn.execute(text("ALTER TABLE raw_emails ADD COLUMN conversation_id VARCHAR(200)"))

    create_tables()
    db = SessionLocal()
    try:
        run_seed(db)
        mail_sync._cleanup_database_records(db)
    finally:
        db.close()

    poller = None
    interval = mail_sync.settings()["interval_minutes"]
    if mail_sync.is_configured() and interval > 0:
        log.warning("Mailbox polling enabled: every %s min", interval)
        poller = asyncio.create_task(_poll_mailbox(interval))
    yield
    if poller:
        poller.cancel()

app = FastAPI(title="InboxDesk API", lifespan=lifespan)

# The frontend authenticates with an Authorization header (no cookies), so credentials are not allowed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Everything except /api/auth/login needs a valid session; write actions also check the admin role.
logged_in = [Depends(get_current_user)]
app.include_router(auth.router, prefix="/api")
app.include_router(config.router, prefix="/api", dependencies=logged_in)
app.include_router(upload.router, prefix="/api", dependencies=logged_in)
app.include_router(dashboard.router, prefix="/api", dependencies=logged_in)
app.include_router(export.router, prefix="/api", dependencies=logged_in)
app.include_router(mail.router, prefix="/api", dependencies=logged_in)

@app.get("/")
def read_root():
    return {"status": "ok", "app": "InboxDesk API"}

