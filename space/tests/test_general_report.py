"""General-report: mini informe servidor para notificaciones Android."""
import pathlib, sqlite3
from app.original_reports import general_report
ROOT=pathlib.Path(__file__).resolve().parents[1]
MAIN=(ROOT/'app/main.py').read_text(encoding='utf-8')

def test_general_report_endpoint_registered():
    assert '@app.get("/api/general-report")' in MAIN
    assert 'general_report(c, date)' in MAIN

def test_general_report_empty_business_shape():
    c=sqlite3.connect(':memory:'); c.row_factory=sqlite3.Row
    r=general_report(c,'2026-08-23')
    assert r['date']=='2026-08-23' and len(r['fingerprint'])==64
    assert r['inventory']['low_stock_count']==0
    assert r['inventory']['out_of_stock_count']==0
    assert set(r['reports'])>={'existencias','ventas-periodo','top-ventas','submayor'}
