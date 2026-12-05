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

def test_chain_settings_allow_valid_custom_interface():
    config = {
        "interface": {
            "mode": "custom",
            "version": "1.2.0",
            "config": {
                "name": "Interfaz de cadena",
                "version": "1.2.0",
                "theme": {"--accent": "#173b5b"},
                "enabled_modules": ["sales", "inventory"],
                "layout": [{"id": "sales", "position": 0}],
                "custom_fields": [],
            },
        }
    }
    assert _validate_settings_config(config)["interface"]["mode"] == "custom"


def test_chain_settings_reject_invalid_custom_interface():
    with pytest.raises(Exception):
        _validate_settings_config({"interface": {"mode": "custom", "config": {"version": "1.0.0", "theme": "not-an-object"}}})
