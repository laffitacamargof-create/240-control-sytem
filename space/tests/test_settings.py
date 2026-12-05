import pytest

from app.main import _validate_settings_config


def test_business_settings_allow_supported_preferences():
    config = {
        "theme": "midnight",
        "module_themes": {"sales": "arctic"},
        "exchange_rates": {"USD": 410.0, "EUR": 455.0},
        "currency_mode": "manual",
    }
    assert _validate_settings_config(config) == config


@pytest.mark.parametrize(
    "config",
    [
        {"theme": "unknown"},
        {"currency_mode": "automatic-ish"},
        {"exchange_rates": {"USD": -1, "EUR": 450}},
        {"module_themes": {"sales": "not-a-theme"}},
        {"unexpected": "not allowed"},
        {"exchange_rates": []},
    ],
)
def test_business_settings_reject_invalid_values(config):
    with pytest.raises(Exception):
        _validate_settings_config(config)
