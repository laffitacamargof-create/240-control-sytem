from app.main import _filter_report_date_range


def test_monthly_report_intervals_include_any_overlapping_part_of_month():
    rows = [
        {"Periodo": "2026-01", "Importe": 10},
        {"Periodo": "2026-02", "Importe": 20},
        {"Periodo": "2026-03", "Importe": 30},
    ]
    result = _filter_report_date_range(rows, "2026-01-15", "2026-02-10")
    assert [row["Periodo"] for row in result] == ["2026-01", "2026-02"]


def test_daily_report_interval_is_inclusive():
    rows = [{"Fecha": "2026-01-14"}, {"Fecha": "2026-01-15"}, {"Fecha": "2026-01-16"}]
    result = _filter_report_date_range(rows, "2026-01-15", "2026-01-15")
    assert result == [{"Fecha": "2026-01-15"}]
