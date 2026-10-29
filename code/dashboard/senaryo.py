"""Yük senaryosu: kısa tepe-vadi, üç sistem sırayla, her biri kendi yığınıyla (K29 #2, K32 #1, #2, #5). Süreler önde
(K31 #4). Ayrıca adım 23'ün aynı tepelerdeki kayıtlı ölçümü (asıl kanıt)."""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from dashboard import common as C

PROFILE_TEXT = {
    "s1_alti": "S1'in kapasitesinin altında tepe (840 istek/sn): üç sistem de dayanır; S2'nin acil kuyruğu ve S3'ün "
               "bekleyen doğrulamaları birikir, vadide erir.",
    "s1_ustu": "S1'in kapasitesinin üstünde tepe (1.380 istek/sn): S1 ve S2 aşırı yüklenir (binlerce bağlantı hatası "
               "ve zaman aşımı beklenir); S3 de bu hızda sınırda (açık döngü kapasitesi ~1.140–1.280/sn, adım 23); 4 GB "
               "VM'de S3'ün belleği daralır.",
}
ORDER = ["S3api4", "S2api4", "S1"]
TIME_ROWS = [("İlk yanıt (karar)", "first"), ("Açıklama hazır", "ready"), ("Kendi doğrulanmış açıklaması", "own")]


def _color(run_key):
    return C.COLOR[C.RUN_KEY[run_key]]


def _label(run_key):
    return C.LABEL[C.RUN_KEY[run_key]]


def _scenario_dirs() -> list[Path]:
    root = C.RAW / "senaryo"
    if not root.exists():
        return []
    return sorted([p for p in root.iterdir() if p.is_dir() and any((p / s / "summary.json").exists() for s in ORDER)],
                  reverse=True)


def _time_table(summaries: dict, peak: bool) -> pd.DataFrame:
    """Sistem × (süre türü, p50/p95/p99). peak=True: tepe dönemi; False: bütün koşum."""
    rows = []
    for key in ORDER:
        s = summaries.get(key)
        if not s:
            continue
        for name, base in TIME_ROWS:
            row = {"Sistem": _label(key), "Süre": name}
            for p in (50, 95, 99):
                k = f"{base}_peak_p{p}" if peak else f"{base}_all_p{p}" if f"{base}_all_p{p}" in s else f"{base}_p{p}"
                row[f"p{p}"] = s.get(k)
            rows.append(row)
    return pd.DataFrame(rows)


def _summary_table(summaries: dict) -> pd.DataFrame:
    rows = []
    for key in ORDER:
        s = summaries.get(key)
        if not s:
            continue
        n = s.get("n_requests") or 0
        disc = s.get("discrepancy_rate")
        valid = s.get("valid_protocol", s.get("valid"))
        rows.append({"Sistem": _label(key), "İstek": C.tr_num(n),
                     "Hata": f"{C.tr_num(s.get('n_http_errors'))} (%{C.tr_num(100 * (s.get('http_error_share') or 0), 2)})",
                     "Zaman aşımı": C.tr_num(s.get("n_timeouts")),
                     "Ön açıklama sunulan": f"%{C.tr_num(100 * (s.get('served_share') or 0), 1)}",
                     "Tepe CPU (çekirdek)": C.tr_num(s.get("cpu_peak_cores_30s") or 0, 2),
                     "CPU ms / istek": C.tr_num(s.get("cpu_ms_per_request") or 0, 2),
                     "Kritik tutarsızlık": "—" if disc in (None, "") or pd.isna(disc) else f"%{C.tr_num(100 * disc, 1)}",
                     "Bellek en çok (MB)": C.tr_num(s.get("mem_total_max")),
                     "Protokol": "—" if valid is None or (isinstance(valid, float) and pd.isna(valid))
                     else ("geçerli" if bool(valid) else "GEÇERSİZ")})
    return pd.DataFrame(rows)


def _time_chart(T: pd.DataFrame, title: str):
    fig = go.Figure()
    for (sys_lab, g) in T.groupby("Sistem", sort=False):
        key = next(k for k in ORDER if _label(k) == sys_lab)
        fig.add_bar(name=sys_lab, x=g["Süre"], y=g["p95"], marker_color=_color(key),
                    text=[C.ms(v) for v in g["p95"]], textposition="outside",
                    error_y=dict(type="data", symmetric=False, array=(g["p99"] - g["p95"]).clip(lower=0),
                                 arrayminus=(g["p95"] - g["p50"]).clip(lower=0)))
    fig.update_layout(barmode="group", yaxis=dict(type="log", dtick=1, title="ms (log): çubuk p95, alt uç p50, üst uç p99"),
                      title=dict(text=title, y=0.98), height=460, margin=dict(t=90, b=10),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0))
    return fig


def _series_chart(secs: dict, title: str):
    """secs: run_key → saniyelik DataFrame (sec, sent, first_p95, ready_p95, urgent_depth, pending_verify, cpu_total)."""
    fig = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.04,
                        subplot_titles=("Gönderilen istek / sn", "İlk yanıt p95 (ms, log)",
                                        "Açıklama hazır p95 (ms, log)", "Kuyruklar: acil (düz) · bekleyen doğrulama (kesikli)"))
    for key in ORDER:
        d = secs.get(key)
        if d is None or not len(d):
            continue
        d = d.sort_values("sec")
        x = d["sec"] / 60.0
        kw = dict(line=dict(color=_color(key), width=1.6), legendgroup=key)
        fig.add_trace(go.Scatter(x=x, y=d["sent"], name=_label(key), **kw), 1, 1)
        for row, col in ((2, "first_p95"), (3, "ready_p95")):
            if col in d:
                fig.add_trace(go.Scatter(x=x, y=d[col].rolling(5, min_periods=1).median(), showlegend=False, **kw), row, 1)
        if "urgent_depth" in d:
            fig.add_trace(go.Scatter(x=x, y=d["urgent_depth"], showlegend=False, **kw), 4, 1)
        if "pending_verify" in d and d["pending_verify"].fillna(0).max() > 0:
            fig.add_trace(go.Scatter(x=x, y=d["pending_verify"], showlegend=False,
                                     line=dict(color=_color(key), width=1.4, dash="dash"), legendgroup=key), 4, 1)
    fig.update_yaxes(type="log", row=2, col=1)
    fig.update_yaxes(type="log", row=3, col=1)
    fig.update_xaxes(title_text="Zaman (dk)", row=4, col=1)
    fig.update_layout(height=920, title=dict(text=title, y=0.995), margin=dict(t=100, b=10),
                      legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0))
    return fig


def _live(hs: dict):
    """Senaryo sürerken: aşama, geçen süre, kuyruklar (anlık görüntülerden) ve çözülmüş isteklerin gecikmesi."""
    st.info(f"**{hs.get('phase')}** · profil {hs.get('profile')} · başlangıçtan bu yana "
            f"{C.tr_num((time.time() - hs.get('started_at', time.time())) / 60, 1)} dk")
    done = hs.get("systems") or {}
    st.write("Biten sistemler: " + (", ".join(_label(k) for k in done) if done else "henüz yok"))
    rd = hs.get("current_dir")
    if not rd:
        return
    rd = C.RAW / rd
    # D8: canlı görünüm HAFİF olmalı — arayüz konteyneri yük istemcisiyle aynı çekirdeklerde (6–7). İstek dosyaları
    # okunmaz; yalnızca anlık görüntü dosyasının (saniyede bir satır) son 10 dakikası.
    f = rd / "snapshots.csv"
    if not f.exists():
        return
    try:
        snaps = pd.read_csv(f, usecols=["t", "urgent_depth", "pending_verify", "vm_memavailable_mb"]).tail(600)
    except Exception:
        return
    if not len(snaps):
        return
    last = snaps.iloc[-1]
    cols = st.columns(3)
    cols[0].metric("Acil kuyruk", C.tr_num(last.get("urgent_depth")))
    cols[1].metric("Bekleyen doğrulama", C.tr_num(last.get("pending_verify")))
    cols[2].metric("VM'de boş bellek (MB)", C.tr_num(last.get("vm_memavailable_mb")))
    t0 = snaps["t"].iloc[0]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=(snaps["t"] - t0) / 60, y=snaps["urgent_depth"], name="acil kuyruk"))
    fig.add_trace(go.Scatter(x=(snaps["t"] - t0) / 60, y=snaps["pending_verify"], name="bekleyen doğrulama",
                             line=dict(dash="dash")))
    fig.update_layout(height=260, margin=dict(t=10, b=10), xaxis_title="dk", legend=dict(orientation="h"))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Canlı görünüm yalnızca kuyrukları gösterir (hafif); gecikmeler sistem bitince özetten hesaplanır. Bu sayfayı "
               "senaryo sırasında açık tutmak ölçümü etkileyebilir (arayüz ve istemci aynı çekirdeklerde; D8).")


def _show_results(summaries: dict, secs: dict, title: str, note: str):
    st.markdown(f"### {title}")
    st.caption(note)
    T = _time_table(summaries, peak=True)
    if len(T):
        st.plotly_chart(_time_chart(T, "Tepe dönemindeki süreler"), use_container_width=True)
        show = T.copy()
        for p in ("p50", "p95", "p99"):
            show[p] = show[p].map(C.ms)
        st.dataframe(show, hide_index=True, use_container_width=True)
    TA = _time_table(summaries, peak=False)
    if len(TA):
        with st.expander("Bütün koşumdaki süreler (durgun + tepe + vadi)"):
            show = TA.copy()
            for p in ("p50", "p95", "p99"):
                show[p] = show[p].map(C.ms)
            st.dataframe(show, hide_index=True, use_container_width=True)
    st.dataframe(_summary_table(summaries), hide_index=True, use_container_width=True)
    st.caption("Protokol: adım 17/21/23 geçerlilik ölçütleri (dış CPU ≤ %18, istemci gecikmesi ≤ 10 ms; 30 sn pencerelerin en "
               "çok %10'u). Aşırı yükte sistem kırılınca istemcinin zamanlaması bozulur ve koşum GEÇERSİZ çıkar (adım 23 D15): "
               "o sistemin sayıları betimleyicidir.")
    if secs:
        st.plotly_chart(_series_chart(secs, "Zamana göre"), use_container_width=True)


def _recorded_step23(profile: str):
    d = C.RESULTS / "step23_uctan_uca" / "tepe_vadi" / "data"
    fs, fsec = d / "step23_tepe_vadi_summary.csv", d / "step23_tepe_vadi_seconds.csv.gz"
    if not fs.exists():
        st.info("Adım 23'ün kayıtlı verisi bulunamadı (results/step23_uctan_uca/tepe_vadi/data).")
        return
    S = pd.read_csv(fs)
    S = S[S["profile"] == profile]
    summ = {k: g.median(numeric_only=True).to_dict() for k, g in S.groupby("system")}
    secs = {}
    if fsec.exists():
        X = pd.read_csv(fsec)
        X = X[X["profile"] == profile]
        cols = [c for c in ("sent", "first_p95", "ready_p95", "urgent_depth", "pending_verify") if c in X]
        for k, g in X.groupby("system"):
            secs[k] = g.groupby("sec")[cols].median().reset_index()
    _show_results(summ, secs, "Kayıtlı ölçüm: adım 23 tepe-vadi (asıl kanıt)",
                  "3 tekrarın ortancası; profil: 2 dk durgun 40/sn → 70 sn tepe → 6,8 dk vadi; her sistem kendi "
                  "yığınıyla, protokol (dış CPU, istemci gecikmesi) geçerli koşumlar. Ayrıntı: Bulgular ve "
                  "results/step23_uctan_uca/tepe_vadi/.")


def render():
    st.title("Yük senaryosu")
    st.caption("Kısa bir tepe-vadi yükü üç sisteme SIRAYLA uygulanır; her sistem kendi yığınıyla, adım 23'teki "
               "yapılandırmasıyla (S1 5 API süreci, S2/S3 4; sistem 6 çekirdek, istemci ayrı 2 çekirdek). Aynı "
               "başvurular, aynı zamanlama. Senaryo sürerken Canlı sayfanın yığını kapalıdır.")
    hs = C.host_status()
    tab_run, tab_rec = st.tabs(["Senaryoyu koş / son sonuç", "Kayıtlı ölçüm (adım 23)"])
    with tab_run:
        if hs is None:
            st.warning(f"Host çalıştırıcısına ulaşılamıyor ({C.HOST_URL}). Host'ta: `python -m benchmark.site_host serve`. "
                       "Kayıtlı senaryolar ve adım 23 ölçümü yine görüntülenebilir.")
        profs = (hs or {}).get("profiles") or {}
        c1, c2 = st.columns(2)
        for col, name in zip((c1, c2), ("s1_alti", "s1_ustu")):
            with col.container(border=True):
                p = profs.get(name)
                st.markdown(f"**{'S1 altı' if name == 's1_alti' else 'S1 üstü'}** — " + PROFILE_TEXT[name])
                if p:
                    st.caption(f"Durgun {p['low']}/sn {p['cycle'][0]} sn → tepe {C.tr_num(p['peak'])}/sn ({p['cycle'][1]} sn; "
                               f"{p['ramp']} sn yükseliş + düz + {p['ramp']} sn iniş) → vadi {p['cycle'][2]} sn. "
                               "Sistem başına yığın açma + boşalma ile toplam ~12–20 dk.")
                if st.button("Başlat", key=f"start_{name}", disabled=not hs or bool(hs.get("running"))):
                    r = C.host_start(name)
                    (st.success if r.get("ok") else st.error)(r.get("error") or "Senaryo başladı.")
                    time.sleep(1)
                    st.rerun()

        @st.fragment(run_every="3s")
        def live():
            h = C.host_status()
            if h and h.get("running"):
                _live(h)
            elif h and h.get("phase") == "hata":
                st.error(f"Senaryo hatayla bitti: {h.get('error')}")

        live()
        dirs = _scenario_dirs()
        if dirs:
            pick = st.selectbox("Tamamlanmış senaryo", dirs, format_func=lambda p: p.name)
            summ, secs = {}, {}
            for key in ORDER:
                f = pick / key / "summary.json"
                if f.exists():
                    summ[key] = json.loads(f.read_text())
                fs = pick / key / "seconds.csv"
                if fs.exists():
                    secs[key] = pd.read_csv(fs)
            prof = next(iter(summ.values()))["profile"] if summ else {}
            _show_results(summ, secs, f"Senaryo sonucu: {pick.name}",
                          f"Tek koşum (gösterim; boşta kapısı ve tekrar yok). Profil: {json.dumps(prof)}. "
                          "Süreler istemci tarafında (istemci konteyneri → API); kendi açıklaması = S3'te doğrulanmış "
                          "TreeSHAP'ın yazıldığı an.")
        else:
            st.info("Henüz tamamlanmış senaryo yok.")
    with tab_rec:
        prof = st.radio("Profil", ["s1_alti", "s1_ustu"], horizontal=True,
                        format_func=lambda p: "S1 altı (840/sn)" if p == "s1_alti" else "S1 üstü (1.380/sn)")
        _recorded_step23(prof)
