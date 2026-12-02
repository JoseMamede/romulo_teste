import pytest

from config import (
    EnvironmentConfigurationError,
    load_environment_config,
    require_production_write_authorization,
)


def _write_environment_files(tmp_path):
    (tmp_path / '.env.staging').write_text(
        'APP_ENV=staging\n'
        'SUPABASE_URL=https://staging.invalid\n'
        'SUPABASE_PUBLISHABLE_KEY=staging-publishable-fake\n'
        'FLASK_SECRET_KEY=staging-secret-fake\n',
        encoding='utf-8',
    )
    (tmp_path / '.env.production').write_text(
        'APP_ENV=production\n'
        'SUPABASE_URL=https://production.invalid\n'
        'SUPABASE_PUBLISHABLE_KEY=production-publishable-fake\n'
        'FLASK_SECRET_KEY=production-secret-fake\n',
        encoding='utf-8',
    )


def test_staging_ignores_conflicting_inherited_supabase_values(tmp_path):
    _write_environment_files(tmp_path)

    settings = load_environment_config(
        environ={
            'APP_ENV': 'staging',
            'SUPABASE_URL': 'https://inherited-production.invalid',
            'SUPABASE_PUBLISHABLE_KEY': 'inherited-production-key',
            'SUPABASE_SECRET_KEY': 'inherited-production-secret',
            'NEXT_PUBLIC_SUPABASE_URL': 'https://inherited-alias-production.invalid',
            'SUPABASE_SERVICE_ROLE_KEY': 'inherited-alias-production-secret',
        },
        project_dir=tmp_path,
    )

    assert settings['APP_ENV'] == 'staging'
    assert settings['SUPABASE_URL'] == 'https://staging.invalid'
    assert settings['SUPABASE_PUBLISHABLE_KEY'] == 'staging-publishable-fake'
    assert settings['SUPABASE_SECRET_KEY'] == ''


def test_production_is_loaded_only_when_explicitly_selected(tmp_path):
    _write_environment_files(tmp_path)

    with pytest.raises(EnvironmentConfigurationError, match='APP_ENV deve ser definido'):
        load_environment_config(environ={}, project_dir=tmp_path)

    settings = load_environment_config(
        environ={'APP_ENV': 'production'},
        project_dir=tmp_path,
    )

    assert settings['APP_ENV'] == 'production'
    assert settings['SUPABASE_URL'] == 'https://production.invalid'


@pytest.mark.parametrize(
    'environ',
    [
        {},
        {'APP_ENV': ''},
        {'APP_ENV': 'development'},
    ],
)
def test_missing_or_invalid_app_env_stops_configuration(environ, tmp_path):
    _write_environment_files(tmp_path)

    with pytest.raises(EnvironmentConfigurationError):
        load_environment_config(environ=environ, project_dir=tmp_path)


def test_selected_file_must_agree_with_explicit_app_env(tmp_path):
    _write_environment_files(tmp_path)
    (tmp_path / '.env.staging').write_text(
        'APP_ENV=production\nSUPABASE_URL=https://staging.invalid\n',
        encoding='utf-8',
    )

    with pytest.raises(EnvironmentConfigurationError, match='não corresponde'):
        load_environment_config(
            environ={'APP_ENV': 'staging'},
            project_dir=tmp_path,
        )


def test_production_writes_require_separate_authorization():
    with pytest.raises(PermissionError, match='--allow-production-writes'):
        require_production_write_authorization('production', authorized=False)

    require_production_write_authorization('production', authorized=True)
    require_production_write_authorization('staging', authorized=False)


def test_app_factory_requires_environment_before_startup(monkeypatch):
    from app import create_app

    monkeypatch.delenv('APP_ENV', raising=False)

    with pytest.raises(EnvironmentConfigurationError):
        create_app()


def test_admin_script_clients_block_production_before_client_creation(monkeypatch):
    from scripts import cadastrar_produtores, seed_demo

    def unexpected_client(*args, **kwargs):
        pytest.fail('A autorização deve ser verificada antes de criar o cliente Supabase.')

    monkeypatch.setattr(seed_demo, 'create_client', unexpected_client)
    monkeypatch.setattr(cadastrar_produtores, 'create_client', unexpected_client)
    settings = {
        'APP_ENV': 'production',
        'SUPABASE_URL': 'https://production.invalid',
        'SUPABASE_PUBLISHABLE_KEY': 'production-publishable-fake',
        'SUPABASE_SECRET_KEY': 'production-secret-fake',
        'SECRET_KEY': 'test-secret',
        'SECRET_KEY_IS_EPHEMERAL': False,
        'CONTACT_EMAIL': '',
        'CONTACT_WHATSAPP': '',
        'SESSION_COOKIE_SECURE': False,
    }

    with pytest.raises(PermissionError):
        seed_demo.service(settings)

    with pytest.raises(PermissionError):
        cadastrar_produtores.admin_client(settings)
