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
