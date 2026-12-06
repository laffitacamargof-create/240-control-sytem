from app.exchange_rates import parse_public_rates


def test_parse_eltoque_public_usd_and_eur_rates():
    page = """
    <div>1 USD Dólar Estadounidense | | 980.00 CUP</div>
    <div>1 EUR Euro | | 1020.00 CUP</div>
    <div>1 MLC USD en saldo de cuenta bancaria | | 496.59 CUP</div>
    """
    assert parse_public_rates(page) == (980.0, 1020.0)


def test_parse_eltoque_rejects_page_without_both_currencies():
    page = "<div>1 USD Dólar Estadounidense | | 980.00 CUP</div>"
    try:
        parse_public_rates(page)
    except ValueError as exc:
        assert "ambas tasas" in str(exc)
    else:
        raise AssertionError("Expected missing EUR rate to be rejected")


def test_parser_ignores_historical_years_and_reads_currency_rows():
    page = """
    <p>Desde 2021 hasta 2026 se analiza el mercado USD, EUR y MLC.</p>
    <div>1 USD Dólar Estadounidense | | 980.00 CUP</div>
    <div>1 EUR Euro | | 1020.00 CUP</div>
    <div>1 MLC USD en saldo de cuenta bancaria | | 496.59 CUP</div>
    <div>Tasas oficiales USD 919.02 CUP y EUR 993.64 CUP</div>
    """
    assert parse_public_rates(page) == (980.0, 1020.0)

def test_parser_handles_nonbreaking_and_narrow_spaces():
    page = """
    <div>1&nbsp;USD Dólar Estadounidense | | 980.00&nbsp;CUP</div>
    <div>1&#8239;EUR Euro | | 1020.00&#8239;CUP</div>
    """
    assert parse_public_rates(page) == (980.0, 1020.0)


def test_empty_startup_cache_starts_one_background_fetch(monkeypatch):
    import app.exchange_rates as rates

    started = []

    class FakeThread:
        def __init__(self, target, name, daemon):
            self.target = target
            self.name = name
            self.daemon = daemon

        def start(self):
            started.append((self.target, self.name, self.daemon))

    monkeypatch.setattr(rates, "_state", {
        "source": rates.SOURCE_URL, "usd_cup": None, "eur_cup": None,
        "updated_at": None, "checked_at": None, "status": "starting",
        "message": "Esperando la primera consulta."
    })
    monkeypatch.setattr(rates, "_read_cache", lambda: None)
    monkeypatch.setattr(rates, "Thread", FakeThread)
    monkeypatch.setattr(rates, "_initial_refresh_started", False)

    rates.load_cache()
    rates.load_cache()

    assert len(started) == 1
    assert started[0][0] is rates.refresh_once
    assert started[0][2] is True
