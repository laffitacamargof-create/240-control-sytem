from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def test_detail_touch_scroll_chains_vertically():
    html=(ROOT/'space/static/index.html').read_text()
    assert 'overscroll-behavior-y:auto' in html
    assert 'touch-action:pan-x pan-y' in html
def test_create_chain_username_is_business_name():
    html=(ROOT/'space/static/index.html').read_text()
    assert "const username=name.trim().toLowerCase();" in html
