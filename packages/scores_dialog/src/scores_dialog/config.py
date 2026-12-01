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
class DialogSettings:
    postgres_dsn: Optional[str] = None
    postgres_sslmode: str = "verify-full"
    postgres_ssl_cert: Optional[str] = None
    postgres_ssl_key: Optional[str] = None
    postgres_ssl_rootcert: Optional[str] = None
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    output_dir: str = "local/output"

def _env_optional(key: str) -> Optional[str]:
    v = os.environ.get(key, "").strip()
    return v or None

def load_dialog_settings() -> DialogSettings:
    return DialogSettings(
        postgres_dsn=_env_optional("POSTGRES_DSN"),
        postgres_sslmode=os.environ.get("POSTGRES_SSLMODE", "verify-full").strip(),
        postgres_ssl_cert=_env_optional("POSTGRES_SSL_CERT"),
        postgres_ssl_key=_env_optional("POSTGRES_SSL_KEY"),
        postgres_ssl_rootcert=_env_optional("POSTGRES_SSL_ROOTCERT"),
        deepseek_api_key=os.environ.get("DEEPSEEK_API_KEY", "").strip(),
        deepseek_base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip(),
        deepseek_model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat").strip(),
        output_dir=os.environ.get("OUTPUT_DIR", "local/output").strip(),
    )