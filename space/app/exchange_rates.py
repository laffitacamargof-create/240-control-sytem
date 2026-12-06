"""Daily elTOQUE USD/EUR reference-rate fetch and durable cache."""
import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import httpx

SOURCE_URL = "https://eltoque.com/tasas-de-cambio-cuba"
CACHE_PATH = Path(os.getenv("CS240_DATA_DIR", "/tmp/cs240-data")) / "eltoque_rates.json"
_state = {
    "source": SOURCE_URL, "usd_cup": None, "eur_cup": None,
    "updated_at": None, "checked_at": None, "status": "starting",
    "message": "Esperando la primera consulta."
}


def _read_cache():
    global _state
    try:
        data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("usd_cup") and data.get("eur_cup"):
            _state.update(data)
            return
    except (OSError, ValueError, TypeError):
        pass
    # Hugging Face's private data dataset survives Space restarts and sleeps.
    token = os.getenv("CS240_HF_DATA_TOKEN", "").strip()
    repo_id = os.getenv("CS240_DATA_REPO_ID", "").strip()
    if not token or not repo_id:
        return
    try:
        from huggingface_hub import hf_hub_download
        remote = hf_hub_download(
            repo_id=repo_id, repo_type="dataset",
            filename="exchange-rates/latest.json", token=token
        )
        data = json.loads(Path(remote).read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("usd_cup") and data.get("eur_cup"):
            _state.update(data)
    except Exception:
        pass


def _rate_from_currency_row(text: str, currency: str):
    """Return the CUP quote attached to the explicit 1 USD/EUR row."""
    pattern = (
        rf"\b1\s*{currency}\b"
        rf".{{0,220}}?([1-9]\d{{2,4}}(?:[.,]\d{{1,2}})?)\s*CUP\b"
    )
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    value = float(match.group(1).replace(",", "."))
    return round(value, 2) if 100 <= value <= 10000 else None


def parse_public_rates(page: str):
    text = html.unescape(page or "")
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[|\u00a0]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    usd = _rate_from_currency_row(text, "USD")
    eur = _rate_from_currency_row(text, "EUR")
    if usd is None or eur is None:
        raise ValueError("No se pudieron identificar ambas tasas USD y EUR en las filas públicas de elTOQUE.")
    return usd, eur


def _save_state():
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = CACHE_PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(_state, ensure_ascii=False), encoding="utf-8")
    temp.replace(CACHE_PATH)
    token = os.getenv("CS240_HF_DATA_TOKEN", "").strip()
    repo_id = os.getenv("CS240_DATA_REPO_ID", "").strip()
    if token and repo_id and _state.get("usd_cup") and _state.get("eur_cup"):
        try:
            from huggingface_hub import HfApi
            HfApi(token=token).upload_file(
                path_or_fileobj=str(CACHE_PATH),
                path_in_repo="exchange-rates/latest.json",
                repo_id=repo_id, repo_type="dataset",
                commit_message="Update daily elTOQUE USD/EUR rates"
            )
        except Exception as exc:
            # The local valid quote remains available if remote persistence is temporarily down.
            _state["remote_persistence"] = "temporarily_unavailable"


def refresh_once():
    now = datetime.now(timezone.utc).isoformat()
    try:
        response = httpx.get(
            SOURCE_URL,
            headers={"User-Agent": "ControlSystem240 exchange-rate monitor/1.0"},
            timeout=25.0, follow_redirects=True
        )
        response.raise_for_status()
        usd, eur = parse_public_rates(response.text)
        _state.update({
            "source": SOURCE_URL, "usd_cup": usd, "eur_cup": eur,
            "updated_at": now, "checked_at": now, "status": "ok",
            "message": "Tasas de referencia obtenidas de las filas públicas de elTOQUE; no requiere token API."
        })
        _save_state()
        return dict(_state)
    except Exception as exc:
        _state["checked_at"] = now
        _state["status"] = "stale" if _state.get("usd_cup") and _state.get("eur_cup") else "unavailable"
        _state["message"] = "No se pudo actualizar elTOQUE; se conserva el último valor válido."
        _state["last_error"] = str(exc)[:240]
        try:
            _save_state()
        except OSError:
            pass
        return dict(_state)


def load_cache():
    _read_cache()


def get_rates():
    return dict(_state)
