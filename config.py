"""Configuração da aplicação carregada somente do arquivo do ambiente escolhido."""

import os
import secrets
from pathlib import Path
from typing import Mapping, TypedDict

from dotenv import dotenv_values


class EnvironmentConfigurationError(RuntimeError):
    """O ambiente solicitado não pode ser carregado com segurança."""


class EnvironmentConfig(TypedDict):
    APP_ENV: str
    SECRET_KEY: str
    SECRET_KEY_IS_EPHEMERAL: bool
    SUPABASE_URL: str
    SUPABASE_PUBLISHABLE_KEY: str
    SUPABASE_SECRET_KEY: str
    CONTACT_EMAIL: str
    CONTACT_WHATSAPP: str
    SESSION_COOKIE_SECURE: bool


def load_environment_config(
    *,
    environ: Mapping[str, str] | None = None,
    project_dir: Path | None = None,
) -> EnvironmentConfig:
    """Carrega apenas o arquivo escolhido por APP_ENV, ignorando outras variáveis herdadas."""
    process_environment = os.environ if environ is None else environ
    selected_environment = process_environment.get("APP_ENV", "").strip().lower()
    if selected_environment not in {"staging", "production"}:
        raise EnvironmentConfigurationError(
            "APP_ENV deve ser definido explicitamente como 'staging' ou 'production' "
            "antes de iniciar a aplicação."
        )

    root = project_dir or Path(__file__).resolve().parent
    env_file = root / f".env.{selected_environment}"
    if not env_file.is_file():
        raise EnvironmentConfigurationError(
            f"O arquivo de configuração para APP_ENV='{selected_environment}' não existe."
        )

    values = dotenv_values(env_file, encoding="utf-8", interpolate=False)
    file_environment = values.get("APP_ENV")
    if file_environment and file_environment.strip().lower() != selected_environment:
        raise EnvironmentConfigurationError(
            f"APP_ENV no arquivo selecionado não corresponde ao ambiente '{selected_environment}'."
        )

    def env_value(*names: str, default: str = "") -> str:
        for name in names:
            value = values.get(name)
            if value and value.strip():
                return value.strip()
        return default

    secret_key = env_value("FLASK_SECRET_KEY", "SECRET_KEY")
    secure_cookie = env_value("SESSION_COOKIE_SECURE").lower() in {
        "1", "true", "yes", "on", "sim"
    }

    return EnvironmentConfig(
        APP_ENV=selected_environment,
        SECRET_KEY=secret_key or secrets.token_hex(32),
        SECRET_KEY_IS_EPHEMERAL=not secret_key,
        SUPABASE_URL=env_value("SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_URL").rstrip("/"),
        SUPABASE_PUBLISHABLE_KEY=env_value(
            "SUPABASE_PUBLISHABLE_KEY",
            "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY",
            "SUPABASE_ANON_KEY",
        ),
        SUPABASE_SECRET_KEY=env_value("SUPABASE_SECRET_KEY", "SUPABASE_SERVICE_ROLE_KEY"),
        CONTACT_EMAIL=env_value("CONTACT_EMAIL"),
        CONTACT_WHATSAPP=env_value("CONTACT_WHATSAPP"),
        SESSION_COOKIE_SECURE=secure_cookie,
    )


def require_production_write_authorization(
    environment: str,
    *,
    authorized: bool,
) -> None:
    if environment == "production" and not authorized:
        raise PermissionError(
            "Escritas administrativas em Production exigem a opção "
            "--allow-production-writes."
        )


class Config:
    SECRET_KEY = ""
    SECRET_KEY_IS_EPHEMERAL = True
    SUPABASE_URL = ""
    SUPABASE_PUBLISHABLE_KEY = ""
    SUPABASE_SECRET_KEY = ""
    CONTACT_EMAIL = ""
    CONTACT_WHATSAPP = ""
    SESSION_COOKIE_SECURE = False

    STORAGE_BUCKET = "product-images"
    MAX_IMAGES_PER_PRODUCT = 6
    MAX_IMAGE_BYTES = 5 * 1024 * 1024
    MAX_CONTENT_LENGTH = 32 * 1024 * 1024

    PRODUCTS_PER_PAGE = 12

    SITE_NAME = "Feito no Seridó"
    SITE_TAGLINE = "Artesanato de Picuí e do Seridó, direto de quem faz"

    SESSION_COOKIE_NAME = "feito_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 14

    WTF_CSRF_TIME_LIMIT = None
