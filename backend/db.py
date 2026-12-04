import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def get_db_connection():
    """Connect to Aiven PostgreSQL, verifying the server with the CA certificate."""
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL is not set in environment variables.")

    ca_path = os.getenv("AIVEN_CA_CERT_PATH") or os.getenv("DB_CA_CERT") or "ca.pem"
    if not os.path.isabs(ca_path):
        ca_path = os.path.join(BASE_DIR, ca_path)
    if not os.path.exists(ca_path):
        raise FileNotFoundError(
            f"Aiven CA certificate not found at '{ca_path}'. "
            "Download ca.pem from the Aiven Console and place it in backend/."
        )

    return psycopg2.connect(
        dsn=db_url,
        sslmode="verify-ca",
        sslrootcert=ca_path,
        cursor_factory=RealDictCursor,
        connect_timeout=10,
    )
