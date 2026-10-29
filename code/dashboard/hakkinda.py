"""Hakkında (K23 #6): etkin ayarlar çalışan servisten canlı (/about, /health) — elle yazılmaz. S1/S2/S3 tanımları."""
import json
import math

import pandas as pd
import streamlit as st

from dashboard import common as C

SYSTEM_SETUP = {          # benchmark/system_compare.SYSTEMS ve adım 23 düzeni (Docker Compose)
    "S1": "api.explain_mode = sync, cache.enabled = false, sonuç deposu API sürecinde; API 5 uvicorn süreci "
          "(TreeSHAP yapabilen süreç sayısı S3'ün 4 acil + 1 doğrulama worker'ına eşit); Redis yalnızca yığının parçası.",
    "S2": "api.explain_mode = async, cache.enabled = false; API 4 süreç, 4 acil worker (Celery solo), doğrulama, "
          "sevkiyat ve Beat; her istek acil kuyrukta TreeSHAP.",
    "S3": "Fast-XAI (adım 22'nin ideal yapılandırması): KD-Tree + marj kapısı + iki aşamalı model + sınıra yakınlara "
          "doğrulama önceliği; API 4 süreç, 4 acil + 1 doğrulama worker'ı, sevkiyat, Beat.",
}


def _kv(d: dict) -> pd.DataFrame:
    return pd.DataFrame([{"Ayar": k, "Değer": json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}
                         for k, v in d.items()])


def render():
    st.title("Hakkında")
    st.caption("Bu sayfadaki ayarlar çalışan servisten canlı okunur (`/about`, `/health`); config dosyası ya da sürüm "
               "değişirse burası da değişir.")
    try:
        a = C.api_get("/about")
        h = C.api_get("/health")
    except Exception as e:
        st.error(f"API'ye ulaşılamıyor ({C.API_URL}): {e}")
        a, h = None, None

    st.subheader("Üç sistem")
    for s in ("S1", "S2", "S3"):
        with st.container(border=True):
            st.markdown(f"**{C.LABEL[s]}** — {C.DESCRIPTION[s]}")
            st.caption(SYSTEM_SETUP[s])
    st.caption("Ortam (adım 22–24): Docker Desktop, Linux arm64 VM (8 CPU, 4 GB), Apple M1 8 GB. Sistem konteynerleri "
               "çekirdek 0–5, yük istemcisi ve arayüz 6–7. Broker Redis 512 MB `noeviction` (AOF), cache Redis 256 MB "
               "`allkeys-lru`. Canlı sayfada üç sistem tek yığında, istek başına seçilir (`system` alanı; "
               "`api.allow_system_override`).")
    if not a:
        return

    e, ix = a["engine"], a.get("index") or {}
    st.subheader("Fast-XAI'nin etkin ayarları")
    c1, c2, c3 = st.columns(3)
    impl = set((e.get("implementation") or {}).values())
    c1.metric("KD-Tree motoru", "C++ (cpp_custom)" if "CppKDTreeEngine" in impl else ", ".join(impl) or e["selected"])
    c1.caption(f"Seçili: {e['selected']} · scipy'ye düşme: {'EVET' if e.get('fallback_to_scipy') else 'hayır'} · "
               f"derleyici: {e.get('cpp_compiler')} · bayraklar: {e.get('cpp_build_flags')}")
    c2.metric("leaf_size / ε", f"{e['leaf_size']} / {C.tr_num(e['epsilon'], 1)}")
    c3.metric("Model sürümü", a["model_version"])
    c3.caption(f"Karar eşiği (Youden J, K4): {C.tr_num(a['decision_threshold'], 4)} · sınır bandı δ (log-odds): "
               f"{C.tr_num(a.get('band_delta'), 4)}")
    if ix:
        d = ix["d"]
        rows = []
        for k in ("accept", "reject"):
            ts = ix["threshold_squared"][k]
            rows.append({"Ağaç": "onay" if k == "accept" else "red", "Centroid": C.tr_num(ix["tree_size"][k]),
                         "Benzerlik eşiği T (normalize)": C.tr_num(math.sqrt(ts / d), 4),
                         "Eşik (gerçek, √d·T)": C.tr_num(math.sqrt(ts), 4),
                         "Marj kapısı g": C.tr_num(ix["margin_gate"][k], 2)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        st.caption(f"Benzerlik uzayı d = {d}: {', '.join(ix['features'])}. Kapı kuralı: "
                   f"{a['config']['cache'].get('margin_gate_rule')} (Wilson %95 üst sınır ≤ "
                   f"{a['config']['cache'].get('margin_gate_target')}). Kümeleme ölçeği "
                   f"{a['config']['clustering'].get('threshold_scale')}; havuz genişletme: onay "
                   f"{a['config']['centroid_pool'].get('expand_accept')}, red {a['config']['centroid_pool'].get('expand_reject')}.")
    v, q = a["config"]["verification"], a["config"]["queues"]
    st.markdown("**Doğrulama ve sevkiyat**")
    st.dataframe(_kv({
        "doğrulama oranı (K17)": v.get("verification_rate"), "strateji": v.get("strategy"),
        "sınıra yakınlara öncelik (K27 #10)": v.get("prioritize_near_boundary"),
        "toplu doğrulama parti boyu": q.get("verify_batch_size"),
        "sevkiyat aralığı (sn, Beat)": q.get("dispatch_interval_seconds"),
        "geri basınç eşiği (acil kuyruk)": q.get("urgent_depth_threshold"),
        "doğrulama kuyruğunda en çok parti": q.get("verify_queue_max_batches"),
        "doğrulama son tarihi (sn)": q.get("max_verification_delay_seconds"),
        "acil worker sayısı": q.get("urgent_workers"),
    }), hide_index=True, use_container_width=True)
    st.markdown("**Servis**")
    st.dataframe(_kv({"açıklama modu": a["explain_mode"], "önbellek": a["cache_enabled"],
                      "istek başına sistem seçimi": a["allow_system_override"],
                      "sonuç TTL (sn)": a["config"]["redis"].get("result_ttl_seconds"),
                      "dedup": a["config"]["redis"].get("dedup_enabled"), "servis yükleme süresi (sn)": a["load_seconds"],
                      "çalışma süresi (sn)": (h or {}).get("uptime_seconds"),
                      "acil kuyruk derinliği": ((h or {}).get("broker") or {}).get("urgent_queue_depth"),
                      "bekleyen doğrulama": ((h or {}).get("verification") or {}).get("pending"),
                      "broker belleği (MB)": ((h or {}).get("broker") or {}).get("used_mb")}),
                 hide_index=True, use_container_width=True)
    st.markdown("**Sürümler**")
    st.dataframe(_kv(a["versions"]), hide_index=True, use_container_width=True)
    with st.expander("Bütün yapılandırma (çalışan servisin config'i)"):
        st.json(a["config"], expanded=False)
