"""Redefine interativamente a senha da compradora fictícia, somente em Staging."""

from __future__ import annotations

import getpass
import os
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from supabase import ClientOptions, create_client  # noqa: E402

from config import (  # noqa: E402
    EnvironmentConfig,
    EnvironmentConfigurationError,
    load_environment_config,
)

TARGET_EMAIL = "cliente@demo.feitonoserido.local"


def load_staging_settings() -> EnvironmentConfig:
    if os.environ.get("APP_ENV") != "staging":
        raise SystemExit("Este script só pode ser executado com APP_ENV=staging.")

    try:
        settings = load_environment_config()
    except EnvironmentConfigurationError as error:
        raise SystemExit(str(error)) from None

    if settings["APP_ENV"] != "staging":
        raise SystemExit("Ambiente diferente de Staging; operação cancelada.")
    if not settings["SUPABASE_URL"] or not settings["SUPABASE_SECRET_KEY"]:
        raise SystemExit(
            "Configure a URL e a chave administrativa de Staging no arquivo .env.staging."
        )
    return settings


def create_staging_client(settings: EnvironmentConfig):
    if settings["APP_ENV"] != "staging":
        raise SystemExit("Ambiente diferente de Staging; operação cancelada.")
    if not settings["SUPABASE_URL"] or not settings["SUPABASE_SECRET_KEY"]:
        raise SystemExit(
            "Configure a URL e a chave administrativa de Staging no arquivo .env.staging."
        )
    return create_client(
        settings["SUPABASE_URL"],
        settings["SUPABASE_SECRET_KEY"],
        options=ClientOptions(auto_refresh_token=False, persist_session=False),
    )


def find_target_user(client):
    page = 1
    while True:
        batch = client.auth.admin.list_users(page=page, per_page=200)
        matches = [user for user in batch if user.email == TARGET_EMAIL]
        if len(matches) > 1:
            raise SystemExit("Encontrada mais de uma conta correspondente; operação cancelada.")
        if matches:
            return matches[0]
        if len(batch) < 200:
            return None
        page += 1


def _read_password(prompt: str) -> str:
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass(prompt)
        except getpass.GetPassWarning:
            raise SystemExit(
                "O terminal não permite entrada sem exibição; operação cancelada."
            ) from None


def reset_target_password(client) -> None:
    user = find_target_user(client)
    if user is None:
        raise SystemExit("A conta fictícia não foi encontrada em Staging.")

    password = _read_password("Nova senha: ")
    if not password:
        raise SystemExit("A senha não pode ser vazia.")
    confirmation = _read_password("Confirme a nova senha: ")
    if password != confirmation:
        raise SystemExit("As senhas não coincidem; nenhuma alteração foi feita.")

    client.auth.admin.update_user_by_id(user.id, {"password": password})


def main() -> None:
    settings = load_staging_settings()
    client = create_staging_client(settings)
    reset_target_password(client)
    print("Senha redefinida para a conta fictícia no Supabase Staging.")


if __name__ == "__main__":
    main()
