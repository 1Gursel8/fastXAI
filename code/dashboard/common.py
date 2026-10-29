"""Adım 24 arayüzü — ortak yardımcılar: API ve çalıştırıcı istemcisi, başvuru verisi, oturum kaydı, renk ve etiketler.

Yollar ortam değişkenlerinden (docker-compose.ui.yml); host'ta doğrudan `streamlit run dashboard/app.py` ile de çalışır
(varsayılanlar depo içi yollar).
"""
import csv
import json
import os
import random
import time
from pathlib import Path

import requests

CODE = Path(__file__).resolve().parents[1]
REPO = CODE.parent
API_URL = os.environ.get("FASTXAI_API_URL", "http://localhost:8000")
HOST_URL = os.environ.get("FASTXAI_HOST_URL", "http://127.0.0.1:8610")
RESULTS = Path(os.environ.get("FASTXAI_UI_RESULTS", str(REPO / "results")))
RAW = Path(os.environ.get("FASTXAI_UI_RAW", str(Path.home() / "fastxai_raw.noindex" / "step24")))
PAYLOADS = Path(os.environ.get("FASTXAI_UI_PAYLOADS", str(CODE / "artifacts" / "step23" / "load" / "payloads_test_20000.jsonl")))
SESSION = Path(os.environ.get("FASTXAI_UI_SESSION", str(CODE / "artifacts" / "step24" / "step24_ui_session.csv")))

# rapor görselleriyle aynı renkler (benchmark/report_style.SERIES, NEUTRAL; adım 23 görselleri)
COLOR = {"S3": "#2a78d6", "S2": "#8a8984", "S1": "#eb6834"}
LABEL = {"S1": "S1 senkron saf TreeSHAP", "S2": "S2 asenkron önbelleksiz", "S3": "S3 Fast-XAI"}
SHORT = {"S1": "S1", "S2": "S2", "S3": "S3 Fast-XAI"}
RUN_KEY = {"S1": "S1", "S2api4": "S2", "S3api4": "S3"}       # senaryo / adım 23 koşum adı → arayüz adı
DESCRIPTION = {
    "S1": "Kredi kararı ve TreeSHAP açıklaması aynı istekte hesaplanır (klasik senkron sistem). Kullanıcı açıklama "
          "bitene kadar bekler.",
    "S2": "Karar anında döner; açıklama her başvuru için TreeSHAP ile acil kuyrukta hesaplanır (asenkron, önbelleksiz; "
          "spec'in ana baseline'ı).",
    "S3": "Karar anında döner; benzer bir geçmiş başvuru (KD-Tree, centroid) bulunur ve marj kapısından geçerse ön "
          "açıklama anında verilir; kullanıcının kendi TreeSHAP açıklaması arka planda doğrulanır. Bulunamazsa S2 gibi.",
}


# ======================================================================== API
_SESSION = requests.Session()                 # kalıcı bağlantı (keep-alive): her istekte TCP kurulmasın


def api_get(path: str, timeout: float = 5.0):
    r = _SESSION.get(f"{API_URL}{path}", timeout=timeout)
    r.raise_for_status()
    return r.json()


def api_alive() -> bool:
    try:
        api_get("/health", timeout=2.0)
        return True
    except Exception:
        return False


def explain_once(features: dict, system: str, application_id: str, poll_timeout_s: float = 45.0) -> dict:
    """Bir başvuruyu bir sisteme gönderir ve açıklama hazır olana (S3'te kendi doğrulanmış açıklaması da) kadar izler.

    Süreler İSTEMCİ tarafında ölçülür (arayüz → API, ağ dahil): first_ms = ilk yanıt; ready_ms = açıklamanın
    kullanıcıya hazır olması (S1: ilk yanıt; S2: acil hattın sonucu; S3: ön açıklama varsa ilk yanıt); own_ms = S3'te
    kullanıcının kendi doğrulanmış açıklaması. Sunucu tarafı ayrıntı `timings_ms` ve GET kaydında.
    """
    t0 = time.perf_counter()
    r = _SESSION.post(f"{API_URL}/predict-and-explain",
                      json={"features": features, "application_id": application_id, "system": system}, timeout=60)
    first_ms = (time.perf_counter() - t0) * 1e3
    if r.status_code != 200:
        return {"system": system, "error": f"HTTP {r.status_code}: {r.text[:300]}", "first_ms": first_ms}
    body = r.json()
    e = body["explanation"]
    out = {"system": system, "first_ms": first_ms, "body": body, "ready_ms": None, "own_ms": None, "final": None,
           "polls": 0}
    if e["stage"] in ("final", "preliminary"):
        out["ready_ms"] = first_ms
    if e["stage"] == "final":
        out["own_ms"] = first_ms
        return out
    # pending (S2/S3 sunulamayan) ya da preliminary (S3: doğrulama arka planda; Beat 5 sn'de bir sevk eder)
    deadline = t0 + poll_timeout_s
    delay = 0.005                                         # yoklama: 5 ms'den başlayıp 0,5 sn'ye kadar seyrelir
    while time.perf_counter() < deadline:
        time.sleep(delay)
        delay = min(delay * 1.3, 0.5)
        out["polls"] += 1
        try:
            g = api_get(f"/explanation/{body['request_id']}")
        except Exception:
            continue
        if g["stage"] == "final":
            now = (time.perf_counter() - t0) * 1e3
            if out["ready_ms"] is None:
                out["ready_ms"] = now
            out["own_ms"] = now
            out["final"] = g
            return out
        if g["stage"] == "failed":
            out["final"] = g
            return out
    out["timeout"] = True
    return out


def warm_up(systems: list[str], exclude_id: str, n: int = 3) -> None:
    """Ölçülen istekten önce her sisteme başka başvurularla birkaç istek (süreleri gösterilmez).

    Neden: tek, soğuk bir istek bağlantı kurulumunu, ısınmamış bir API sürecini (4–5 uvicorn süreci) ve boşta uyuyan
    işlemcinin uyanmasını ölçer (adım 15 bulgusu: seyrek isteklerde ~3 kat yavaş). Ölçümlerde (adım 22–23) de her
    koşumdan önce ısınma vardı."""
    P = payloads()
    rng = random.Random(len(P))
    for s in systems:
        for _ in range(n):
            p = rng.choice(P)
            if str(p.get("application_id")) == str(exclude_id):
                continue
            try:
                _SESSION.post(f"{API_URL}/predict-and-explain", json={"features": p["features"], "system": s,
                                                                      "application_id": "isinma"}, timeout=30)
            except Exception:
                pass


# ======================================================================== çalıştırıcı
def host_status() -> dict | None:
    try:
        return requests.get(f"{HOST_URL}/status", timeout=2.0).json()
    except Exception:
        return None


def host_start(profile: str) -> dict:
    try:
        return requests.post(f"{HOST_URL}/scenario/{profile}", timeout=5.0).json()
    except Exception as e:
        return {"ok": False, "error": f"çalıştırıcıya ulaşılamadı: {e}"}


# ======================================================================== başvurular
_PAYLOADS: list | None = None


def payloads() -> list[dict]:
    """Test kümesinden 20 bin başvuru (adım 22–23 yük gövdeleri; gerçek etiket içermez, K10)."""
    global _PAYLOADS
    if _PAYLOADS is None:
        _PAYLOADS = [json.loads(ln) for ln in open(PAYLOADS)] if PAYLOADS.exists() else []
    return _PAYLOADS


def find_payload(app_id: str) -> dict | None:
    for p in payloads():
        if str(p.get("application_id")) == str(app_id):
            return p
    return None


def random_payload(seed: int | None = None) -> dict | None:
    P = payloads()
    return random.Random(seed).choice(P) if P else None


# ======================================================================== oturum kaydı (K19 §4: step24_ui_session.csv)
SESSION_COLUMNS = ["ts", "page", "system", "application_id", "decision", "probability", "stage0", "served_reason",
                   "first_ms", "ready_ms", "own_ms", "server_total_ms", "treeshap_ms", "cache_ms", "was_updated",
                   "top1_preliminary", "top1_own", "edited_fields"]


def log_session(row: dict) -> None:
    try:
        SESSION.parent.mkdir(parents=True, exist_ok=True)
        new = not SESSION.exists()
        with open(SESSION, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=SESSION_COLUMNS, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **row})
    except OSError:
        pass                                                  # oturum kaydı yazılamazsa arayüz yine çalışır


def ms(v, digits: int = 1) -> str:
    if v is None:
        return "—"
    if v >= 10_000:
        return f"{v / 1e3:,.1f} sn".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{v:,.{digits}f} ms".replace(",", "X").replace(".", ",").replace("X", ".")


def tr_num(v, digits: int = 0) -> str:
    if v is None:
        return "—"
    return f"{v:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")
