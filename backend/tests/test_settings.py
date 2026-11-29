from app.core.settings import Settings


def test_default_settings_are_local_safe() -> None:
    settings = Settings(database_url="")

    assert settings.app_name == "Orange Budol Cloud"
    assert settings.app_env == "development"
    assert settings.database_url == ""
    assert settings.cors_origins == ["http://localhost:3000"]


def test_allowed_origins_are_trimmed() -> None:
    settings = Settings(
        database_url="", allowed_origins="http://localhost:3000, https://example.com"
    )

    assert settings.cors_origins == ["http://localhost:3000", "https://example.com"]
