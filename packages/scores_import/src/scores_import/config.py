import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
_env_path = _PROJECT_ROOT / ".env"
if _env_path.exists():
    load_dotenv(_env_path)


@dataclass
class ImportSettings:
    google_spreadsheet_id: str
    google_application_credentials: str
    postgres_dsn: Optional[str] = None
    postgres_sslmode: str = "verify-full"
    postgres_ssl_cert: Optional[str] = None
    postgres_ssl_key: Optional[str] = None
    postgres_ssl_rootcert: Optional[str] = None
    save_intermediate_json: bool = False
    output_dir: str = "local/output"


def _resolve_path(raw: str) -> str:
    p = Path(raw)
    if not p.is_absolute():
        p = _PROJECT_ROOT / p
    return str(p)


def load_import_settings() -> ImportSettings:
    sid = os.environ.get("GOOGLE_SPREADSHEET_ID", "").strip()
    if not sid:
        raise RuntimeError("GOOGLE_SPREADSHEET_ID не задан. Проверь .env.")

    creds_raw = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    if not creds_raw:
        raise RuntimeError("GOOGLE_APPLICATION_CREDENTIALS не задан. Проверь .env.")

    creds_path = _resolve_path(creds_raw)
    if not Path(creds_path).exists():
        raise RuntimeError(f"Файл ключа не найден: {creds_path}")

    return ImportSettings(
        google_spreadsheet_id=sid,
        google_application_credentials=creds_path,
        postgres_dsn=os.environ.get("POSTGRES_DSN", "").strip() or None,
        postgres_sslmode=os.environ.get("POSTGRES_SSLMODE", "verify-full").strip(),
        postgres_ssl_cert=os.environ.get("POSTGRES_SSL_CERT", "").strip() or None,
        postgres_ssl_key=os.environ.get("POSTGRES_SSL_KEY", "").strip() or None,
        postgres_ssl_rootcert=os.environ.get("POSTGRES_SSL_ROOTCERT", "").strip() or None,
        save_intermediate_json=os.environ.get("SAVE_INTERMEDIATE_JSON", "false").lower() == "true",
        output_dir=os.environ.get("OUTPUT_DIR", "local/output").strip(),
    )