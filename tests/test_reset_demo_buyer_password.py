import secrets
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts import reset_demo_buyer_password as reset_script


def test_production_is_rejected_before_loading_environment(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    loader = Mock(side_effect=AssertionError("Production config must not be loaded."))
    monkeypatch.setattr(reset_script, "load_environment_config", loader)

    with pytest.raises(SystemExit, match="APP_ENV=staging"):
        reset_script.load_staging_settings()

    loader.assert_not_called()


def test_staging_client_uses_only_staging_settings(monkeypatch):
    settings = {
        "APP_ENV": "staging",
        "SUPABASE_URL": "https://staging.invalid",
        "SUPABASE_SECRET_KEY": "fake-staging-admin-key",
    }
    factory = Mock(return_value=object())
    monkeypatch.setattr(reset_script, "create_client", factory)

    reset_script.create_staging_client(settings)

    assert factory.call_args.args == (
        "https://staging.invalid",
        "fake-staging-admin-key",
    )


def test_find_target_user_requires_exact_email_match():
    exact_user = SimpleNamespace(
        email=reset_script.TARGET_EMAIL,
        id="target-user-id",
    )
    near_match = SimpleNamespace(
        email=reset_script.TARGET_EMAIL.upper(),
        id="different-user-id",
    )
    admin = SimpleNamespace(
        list_users=Mock(return_value=[near_match, exact_user])
    )
    client = SimpleNamespace(auth=SimpleNamespace(admin=admin))

    assert reset_script.find_target_user(client) is exact_user


def test_password_reset_updates_only_target_and_does_not_print_password(
    monkeypatch,
    capsys,
):
    password = secrets.token_urlsafe(24)
    target_user = SimpleNamespace(email=reset_script.TARGET_EMAIL, id="target-user-id")
    another_user = SimpleNamespace(email="other@example.invalid", id="other-user-id")
    admin = SimpleNamespace(
        list_users=Mock(return_value=[another_user, target_user]),
        update_user_by_id=Mock(),
    )
    client = SimpleNamespace(auth=SimpleNamespace(admin=admin))
    prompts = iter([password, password])
    monkeypatch.setattr(reset_script, "_read_password", lambda _prompt: next(prompts))

    reset_script.reset_target_password(client)

    admin.update_user_by_id.assert_called_once_with(
        "target-user-id",
        {"password": password},
    )
    output = capsys.readouterr()
    assert password not in output.out
    assert password not in output.err


def test_mismatched_passwords_do_not_update_user(monkeypatch):
    target_user = SimpleNamespace(email=reset_script.TARGET_EMAIL, id="target-user-id")
    admin = SimpleNamespace(
        list_users=Mock(return_value=[target_user]),
        update_user_by_id=Mock(),
    )
    client = SimpleNamespace(auth=SimpleNamespace(admin=admin))
    passwords = iter([secrets.token_urlsafe(24), secrets.token_urlsafe(24)])
    monkeypatch.setattr(reset_script, "_read_password", lambda _prompt: next(passwords))

    with pytest.raises(SystemExit, match="não coincidem"):
        reset_script.reset_target_password(client)

    admin.update_user_by_id.assert_not_called()
