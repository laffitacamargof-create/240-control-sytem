from fastapi.testclient import TestClient
from app import main


def test_report_pagination_does_not_truncate_after_first_thousand(monkeypatch):
    monkeypatch.setenv("CS240_AUTH_REQUIRED", "0")
    rows = [{"row": index} for index in range(1500)]
    monkeypatch.setattr(main, "original_report", lambda *args, **kwargs: rows)
    page = main._original_report_page("ventas-periodo", offset=1200, limit=100)
    assert page["total"] == 1500
    assert len(page["rows"]) == 100
    assert page["rows"][0]["row"] == 1200
    assert page["rows"][-1]["row"] == 1299
    assert page["has_more"] is True
