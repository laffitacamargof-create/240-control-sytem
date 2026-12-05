import pytest

from app.main import _parse_eltoque_rates


def test_parse_eltoque_trmi_payload_maps_ecu_to_eur():
    payload = {
        "tasas": {
            "USD": 395.0,
            "ECU": 440.0,
            "MLC": 270.0,
        },
        "date": "2026-12-05",
    }
    assert _parse_eltoque_rates(payload) == {"USD": 395.0, "EUR": 440.0}


def test_parse_eltoque_accepts_eur_alias():
    assert _parse_eltoque_rates({"rates": {"USD": 400, "EUR": 450}}) == {
        "USD": 400.0,
        "EUR": 450.0,
    }


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        {"tasas": {"USD": 400}},
        {"tasas": {"USD": "not-a-rate", "ECU": 450}},
        {"tasas": {"USD": -1, "ECU": 450}},
    ],
)
def test_parse_eltoque_rejects_incomplete_or_invalid_rates(payload):
    with pytest.raises(ValueError):
        _parse_eltoque_rates(payload)
