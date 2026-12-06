"""Background monitor for public elTOQUE USD/EUR reference rates."""
import html
import json
import os
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

SOURCE_URL = "https://eltoque.com/tasas-de-cambio-cuba"
CACHE_PATH = Path(os.getenv("CS240_DATA_DIR", "/tmp/cs240-data")) / "eltoque_rates.json"
_lock = threading.Lock()
_started = False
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


def _parse_rate(text: str, labels: tuple[str, ...]):
    for label in labels:
        match = re.search(label, text, flags=re.IGNORECASE)
        if not match:
            continue
        window = text[match.end():match.end() + 260]
        # Accept only plausible CUP exchange-rate values, not years or percentages.
        candidates = re.findall(r"(?<![\w])([1-9]\d{2,3}(?:[.,]\d{1,2})?)(?![\w])", window)
        for candidate in candidates:
            try:
                value = float(candidate.replace(",", "."))
            except ValueError:
                continue
            if 100 <= value <= 10000:
                return round(value, 2)
    return None


def parse_public_rates(page: str):
    text = html.unescape(page)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    usd = _parse_rate(text, (r"US\s*\$|USD|D[oó]lar(?: estadounidense)?",))
    eur = _parse_rate(text, (r"EUR|Euro|Euros",))
    if usd is None or eur is None:
        raise ValueError("No se pudieron identificar ambas tasas en la página pública de elTOQUE.")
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
        with _lock:
            _state.update({
                "source": SOURCE_URL, "usd_cup": usd, "eur_cup": eur,
                "updated_at": now, "checked_at": now, "status": "ok",
                "message": "Tasas de referencia obtenidas de la página pública de elTOQUE."
            })
            _save_state()
        return dict(_state)
    except Exception as exc:
        with _lock:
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
    with _lock:
        return dict(_state)


def _run():
    _read_cache()
    interval = max(300, int(os.getenv("ELTOQUE_POLL_SECONDS", "600")))
    while True:
        refresh_once()
        time.sleep(interval)


def start_monitor():
    global _started
    with _lock:
        if _started:
            return
        _started = True
    thread = threading.Thread(target=_run, name="eltoque-rate-monitor", daemon=True)
    thread.start()
