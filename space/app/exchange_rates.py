"""Tasas de cambio CUP/USD/EUR (+MLC si elTOQUE la cotiza) desde la página
pública de elTOQUE, con caché durable y revisión diaria a las 06:00 de Cuba.

El CUC ya no se cotiza en elTOQUE: su tasa la establece cada establecimiento del negocio a mano
en Ajustes (modo manual o campo CUC del modo automático).
"""
import html
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock, Thread
from zoneinfo import ZoneInfo

import httpx

SOURCE_URL = "https://eltoque.com/tasas-de-cambio-cuba"
SOURCE_FALLBACK_URL = "https://eltoque.com/"
SOURCE_URLS = (SOURCE_URL, SOURCE_FALLBACK_URL)
# Respaldo público verificable sin clave: Puente 90 republica el corte de
# elTOQUE citando la fuente. Solo se usa si elTOQUE directo responde 403
# anti-bot al servidor; su MLC puede venir en revisión y no se toma.
MIRROR_URL = "https://www.puente90.com/tasa-de-cambio/"
# Respaldos adicionales sin clave que republican el corte de elTOQUE
# citando la fuente (verificados 2026-12-31: USD 970, EUR 1.010,
# MLC 554). Se intentan en orden si elTOQUE y Puente 90 no responden
# al servidor; el último es la mediana informal republicada.
MIRROR2_URL = "https://echalecuba.com/"
MIRROR3_URL = "https://cubadivisas.com/"
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0.0.0 Safari/537.36")
# Vía oficial y estable: API TRMI de elTOQUE con clave por aplicación.
# La clave vive solo en el entorno del servidor (ELTOQUE_API_TOKEN o
# ELTOQUE_API_KEY), nunca en el repositorio ni en el chat. Sin clave se
# intenta la página pública, que puede responder 403 anti-bot al servidor.
API_URL = "https://tasas.eltoque.com/v1/trmi"
CUBA_TZ = ZoneInfo("America/Havana")
DAILY_HOUR = 6
_initial_refresh_guard = Lock()
_initial_refresh_started = False
_scheduler_guard = Lock()
_refresh_guard = Lock()
_scheduler_started = False
CACHE_PATH = Path(os.getenv("CS240_DATA_DIR", "/tmp/cs240-data")) / "eltoque_rates.json"
_state = {
    "source": SOURCE_URL, "usd_cup": None, "eur_cup": None, "mlc_cup": None,
    "cuc_cup": None,
    "cuc_note": "elTOQUE ya no cotiza el CUC: su tasa se establece a mano en Ajustes.",
    "updated_at": None, "checked_at": None, "source_cut": None,
    "status": "starting",
    "message": "Esperando la primera consulta.",
    "schedule": {"timezone": "America/Havana", "hour": DAILY_HOUR,
                 "description": "Revisión diaria a las 06:00 hora de Cuba."},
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
    """Return the CUP quote attached to the first explicit 1 USD/EUR/MLC row."""
    pattern = (
        rf"\b1\s*{currency}\b"
        rf".{{0,220}}?([0-9][0-9.,]*)\s*CUP\b"
    )
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    return _spanish_number(match.group(1))


def parse_public_rates(page: str):
    """USD y EUR son obligatorios; MLC solo si la página la cotiza ese día."""
    text = html.unescape(page or "")
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[|\s\u2007\u202f]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    usd = _rate_from_currency_row(text, "USD")
    eur = _rate_from_currency_row(text, "EUR")
    if usd is None or eur is None:
        raise ValueError("No se pudieron identificar ambas tasas USD y EUR en las filas públicas de elTOQUE.")
    return usd, eur, _rate_from_currency_row(text, "MLC")

def _spanish_number(raw: str):
    raw = raw.strip()
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", raw):
        raw = raw.replace(".", "")
    try:
        value = float(raw)
    except ValueError:
        return None
    return round(value, 2) if 10 <= value <= 10000 else None


def parse_mirror_rates(page: str):
    """USD/EUR del corte elTOQUE republicado por Puente 90 (sin clave).

    Exige la cita explícita de la fuente y las filas en efectivo; la MLC
    del espejo puede estar en revisión de otro día y nunca se toma.
    """
    text = html.unescape(page or "")
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if "Fuente: elTOQUE" not in text:
        raise ValueError("El espejo público no cita a elTOQUE como fuente.")
    found = {}
    for currency, label in (("USD", "USD en efectivo"), ("EUR", "EUR en efectivo")):
        match = re.search(rf"{label}\s+([0-9][0-9.,]*)\s*CUP\b", text, flags=re.IGNORECASE)
        value = _spanish_number(match.group(1)) if match else None
        if value is None:
            raise ValueError(f"El espejo público no trae la tasa {currency} de elTOQUE.")
        found[currency] = value
    return found["USD"], found["EUR"], None


def _plain_text(page: str) -> str:
    text = html.unescape(page or "")
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_mirror2_rates(page: str):
    """USD/EUR/MLC del corte elTOQUE republicado por Échale Cuba.

    Exige la cita explícita «Fuente: elTOQUE» y las filas 1 USD/EUR/MLC.
    """
    text = _plain_text(page)
    if "Fuente: elTOQUE" not in text:
        raise ValueError("El respaldo no cita a elTOQUE como fuente.")
    usd = _rate_from_currency_row(text, "USD")
    eur = _rate_from_currency_row(text, "EUR")
    if usd is None or eur is None:
        raise ValueError("El respaldo no trae ambas tasas USD y EUR de elTOQUE.")
    return usd, eur, _rate_from_currency_row(text, "MLC")


def parse_mirror3_rates(page: str):
    """USD/EUR de la mediana informal republicada (último respaldo)."""
    text = _plain_text(page)
    if "mercado informal" not in text.lower():
        raise ValueError("El respaldo no declara mercado informal.")
    usd = _rate_from_currency_row(text, "USD")
    eur = _rate_from_currency_row(text, "EUR")
    if eur is None:
        # Formato en vivo: «EUR · euro 1000,00 CUP» (primera aparición,
        # antes de la tabla oficial de bancos).
        match = re.search(r"\bEUR\b[^0-9]{0,30}([0-9][0-9.,]*)\s*CUP\b",
                          text, flags=re.IGNORECASE)
        eur = _spanish_number(match.group(1)) if match else None
    if usd is None or eur is None:
        raise ValueError("El respaldo no trae ambas tasas USD y EUR.")
    return usd, eur, None


_MONTHS_ES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
              "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
              "octubre": 10, "noviembre": 11, "diciembre": 12,
              "ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
              "jul": 7, "ago": 8, "sep": 9, "oct": 9, "nov": 11, "dic": 12}


def source_cut_date(page: str):
    """Fecha del corte que declara la página (ISO), o None si no la trae.

    Puente 90: «Último corte publicado: 28-dic, 8:00 p.m.»; Échale Cuba y
    CubaDivisas: «31 de diciembre de 2026». Sin esta fecha, un espejo con
    el corte viejo parecería fresco solo por haberse consultado hoy.
    """
    text = _plain_text(page)
    match = re.search(r"[ÚU]ltimo corte publicado:\s*(\d{1,2})-([a-záéí]{3})",
                      text, flags=re.IGNORECASE)
    if match and match.group(2).lower() in _MONTHS_ES:
        today = datetime.now(CUBA_TZ).date()
        try:
            cut = today.replace(month=_MONTHS_ES[match.group(2).lower()],
                                day=int(match.group(1)))
        except ValueError:
            return None
        if (cut - today).days > 1:  # corte de diciembre leído en enero
            cut = cut.replace(year=cut.year - 1)
        return cut.isoformat()
    match = re.search(r"(\d{1,2}) de (" + "|".join(
        m for m in _MONTHS_ES if len(m) > 3) + r") de (\d{4})",
        text, flags=re.IGNORECASE)
    if match:
        try:
            return datetime(int(match.group(3)),
                            _MONTHS_ES[match.group(2).lower()],
                            int(match.group(1))).date().isoformat()
        except ValueError:
            return None
    return None


def _api_token() -> str:
    return (os.getenv("ELTOQUE_API_TOKEN", "") or os.getenv("ELTOQUE_API_KEY", "")).strip()


def _valid_rate(value):
    try:
        number = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None
    return round(number, 2) if 10 <= number <= 10000 else None


def parse_trmi_payload(payload):
    """Extrae USD/EUR/MLC de la respuesta JSON de la API TRMI.

    La API devuelve las medianas por moneda; la forma exacta puede anidar
    los valores (tasas/data) o darlos como número o como objeto con
    mediana/valor. Se busca recursivamente la primera cotización válida
    de cada moneda sin inventar valores: USD y EUR son obligatorios y
    MLC solo aparece si viene cotizada.
    """
    found = {}

    def visit(node):
        if isinstance(node, dict):
            for key, value in node.items():
                currency = str(key).strip().upper()
                if currency in {"USD", "EUR", "MLC"} and currency not in found:
                    rate = _valid_rate(value)
                    if rate is None and isinstance(value, dict):
                        for field in ("median", "mediana", "value", "valor", "rate", "tasa", "cup", "CUP"):
                            rate = _valid_rate(value.get(field))
                            if rate is not None:
                                break
                    if rate is not None:
                        found[currency] = rate
                visit(value)
        elif isinstance(node, list):
            for item in node:
                visit(item)

    visit(payload)
    if "USD" not in found or "EUR" not in found:
        raise ValueError("La API TRMI de elTOQUE no devolvió ambas tasas USD y EUR.")
    return found["USD"], found["EUR"], found.get("MLC")


def _fetch_official_api():
    token = _api_token()
    if not token:
        return None
    response = httpx.get(
        API_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "ControlSystem240/1.0",
        },
        timeout=25.0, follow_redirects=True
    )
    response.raise_for_status()
    return parse_trmi_payload(response.json())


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
        except Exception:
            _state["remote_persistence"] = "temporarily_unavailable"


def _refresh_once_locked():
    now = datetime.now(timezone.utc).isoformat()
    errors = []
    if _api_token():
        try:
            usd, eur, mlc = _fetch_official_api()
            _state.update({
                "source": API_URL, "usd_cup": usd, "eur_cup": eur,
                "mlc_cup": mlc, "cuc_cup": None, "source_cut": None,
                "updated_at": now, "checked_at": now, "status": "ok",
                "message": "Tasas de referencia obtenidas de la API oficial TRMI de elTOQUE (fuente: elTOQUE)."
            })
            _state.pop("last_error", None)
            _save_state()
            return dict(_state)
        except Exception as exc:
            errors.append(f"{API_URL}: {type(exc).__name__}: {str(exc)[:120]}")
    for source_url in SOURCE_URLS:
        try:
            response = httpx.get(
                source_url,
                headers={
                    "User-Agent": BROWSER_UA,
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "es,en;q=0.8",
                },
                timeout=25.0, follow_redirects=True
            )
            response.raise_for_status()
            usd, eur, mlc = parse_public_rates(response.text)
            _state.update({
                "source": source_url, "usd_cup": usd, "eur_cup": eur,
                "mlc_cup": mlc, "cuc_cup": None,
                "source_cut": source_cut_date(response.text),
                "updated_at": now, "checked_at": now, "status": "ok",
                "message": "Tasas de referencia obtenidas de la página pública de elTOQUE; no requiere token API."
            })
            _state.pop("last_error", None)
            _save_state()
            return dict(_state)
        except Exception as exc:
            errors.append(f"{source_url}: {type(exc).__name__}: {str(exc)[:120]}")
    # Respaldos sin clave: se consultan todos y gana el corte más
    # fresco que cada página declara (Puente 90 puede traer el corte de
    # hace días aunque se consulte hoy). A igual fecha gana Échale Cuba
    # (cita elTOQUE y trae MLC), después Puente 90 y por último la
    # mediana informal de CubaDivisas.
    candidates = []
    for mirror_url, parser, note, preference in (
        (MIRROR2_URL, parse_mirror2_rates,
         "Tasas de elTOQUE obtenidas del corte público republicado por Échale Cuba (fuente: elTOQUE), sin clave; elTOQUE directo bloqueó al servidor.", 3),
        (MIRROR_URL, parse_mirror_rates,
         "Tasas de elTOQUE obtenidas del corte público republicado por Puente 90 (fuente: elTOQUE), sin clave; elTOQUE directo bloqueó al servidor.", 2),
        (MIRROR3_URL, parse_mirror3_rates,
         "Tasas de la mediana informal republicada por CubaDivisas, sin clave; elTOQUE directo bloqueó al servidor.", 1),
    ):
        try:
            response = httpx.get(
                mirror_url,
                headers={
                    "User-Agent": BROWSER_UA,
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "es,en;q=0.8",
                },
                timeout=25.0, follow_redirects=True
            )
            response.raise_for_status()
            usd, eur, mlc = parser(response.text)
            cut = source_cut_date(response.text)
            candidates.append((cut or "", preference, mirror_url,
                               usd, eur, mlc, cut, note))
        except Exception as exc:
            errors.append(f"{mirror_url}: {type(exc).__name__}: {str(exc)[:120]}")
    if candidates:
        candidates.sort(key=lambda c: (c[0], c[1]), reverse=True)
        _, _, mirror_url, usd, eur, mlc, cut, note = candidates[0]
        _state.update({
            "source": mirror_url, "usd_cup": usd, "eur_cup": eur,
            "mlc_cup": mlc, "cuc_cup": None, "source_cut": cut,
            "updated_at": now, "checked_at": now, "status": "ok",
            "message": note + (f" Corte de la fuente: {cut}." if cut else "")
        })
        _state.pop("last_error", None)
        _save_state()
        return dict(_state)
    _state["checked_at"] = now
    _state["status"] = "stale" if _state.get("usd_cup") and _state.get("eur_cup") else "unavailable"
    _state["message"] = "No se pudo actualizar elTOQUE; se conserva el último valor válido."
    _state["last_error"] = " | ".join(errors)[:700]
    try:
        _save_state()
    except OSError:
        pass
    return dict(_state)


def refresh_once():
    """Una sola revisión a la vez; las demás devuelven el estado vigente."""
    if not _refresh_guard.acquire(blocking=False):
        return dict(_state)
    try:
        return _refresh_once_locked()
    finally:
        _refresh_guard.release()


def _refresh_in_background():
    Thread(target=refresh_once, name="cs240-eltoque-refresh", daemon=True).start()


def _checked_cuba_date():
    checked = _state.get("checked_at")
    if not checked:
        return None
    try:
        return datetime.fromisoformat(str(checked).replace("Z", "+00:00")).astimezone(CUBA_TZ).date()
    except ValueError:
        return None


def daily_due(now_cuba: datetime | None = None) -> bool:
    """True desde las 06:00 de Cuba si hoy aún no hubo revisión correcta."""
    now_cuba = now_cuba or datetime.now(CUBA_TZ)
    if now_cuba.hour < DAILY_HOUR:
        return False
    if _state.get("status") == "ok" and _checked_cuba_date() == now_cuba.date():
        cut = _state.get("source_cut")
        if cut and str(cut) < now_cuba.date().isoformat():
            # El valor guardado es de un corte anterior a hoy: no es
            # fresco aunque se haya consultado hoy. Se reintenta como
            # máximo una vez por hora hasta recoger un corte de hoy.
            try:
                checked = datetime.fromisoformat(
                    str(_state.get("checked_at")).replace("Z", "+00:00"))
                if checked.tzinfo is None:
                    checked = checked.replace(tzinfo=timezone.utc)
                return (now_cuba - checked.astimezone(CUBA_TZ)).total_seconds() >= 3600
            except (TypeError, ValueError):
                return True
        # El espejo público corta a las 08:00/20:00: la revisión de las
        # 06:00 toma el último corte y a las 08:10 se repite una vez
        # para recoger el corte nuevo de la mañana.
        if _state.get("source") in (MIRROR_URL, MIRROR2_URL, MIRROR3_URL) and now_cuba.hour >= 8:
            checked = _state.get("checked_at")
            try:
                checked_hour = datetime.fromisoformat(
                    str(checked).replace("Z", "+00:00")).astimezone(CUBA_TZ).hour
            except (TypeError, ValueError):
                checked_hour = 0
            return checked_hour < 8
        return False
    return True


def _daily_loop(poll_seconds: int = 60):
    while True:
        try:
            if daily_due():
                refresh_once()
        except Exception:
            pass
        time.sleep(poll_seconds)


def start_daily_scheduler():
    """Hilo diario: a las 06:00 hora de Cuba revisa elTOQUE (dólar y euro).

    Si el servidor estaba dormido y despierta después de las 06:00 sin
    revisión de hoy, la hace al despertar. La receta programada externa
    (eltoque-daily-rates) despierta el servidor a esa hora.
    """
    global _scheduler_started
    with _scheduler_guard:
        if _scheduler_started:
            return
        _scheduler_started = True
    Thread(target=_daily_loop, name="cs240-eltoque-daily-6am", daemon=True).start()


def load_cache():
    """Load the durable quote and fetch once on startup if no valid cache exists."""
    global _initial_refresh_started
    _read_cache()
    if _state.get("usd_cup") and _state.get("eur_cup") and not daily_due():
        return
    with _initial_refresh_guard:
        if _initial_refresh_started:
            return
        _initial_refresh_started = True
        _refresh_in_background()


def get_rates():
    if daily_due():
        _refresh_in_background()
    result = dict(_state)
    result["cuba_now"] = datetime.now(CUBA_TZ).isoformat()
    result["daily_due"] = daily_due()
    return result
