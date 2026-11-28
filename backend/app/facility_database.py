
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ENV_FILE)

FACILITY_DATABASE_URL = os.getenv("FACILITY_DATABASE_URL")

if not FACILITY_DATABASE_URL:
    raise RuntimeError(
        "FACILITY_DATABASE_URL is not configured. "
        "Please check backend/.env."
    )

facility_engine = create_engine(
    FACILITY_DATABASE_URL,
    pool_pre_ping=True,
)

FacilitySessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=facility_engine,
)


def get_facility_db():
    """Provide a separate session for facility database queries."""
    db = FacilitySessionLocal()

    try:
        yield db
    finally:
        db.close()
