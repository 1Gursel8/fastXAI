"""Canlı: tek başvuru, üç sistem yan yana (K29 E, K31 #4, K32 #3). Gösterim — ölçüm değil."""
import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import common as C

EDIT_EXTRA = ["AMT_CREDIT", "AMT_ANNUITY", "AMT_INCOME_TOTAL"]
FIELD_HELP = {
    "EXT_SOURCE_1": "Dış kaynak puanı 1 (0–1; yüksek = düşük risk)", "EXT_SOURCE_2": "Dış kaynak puanı 2 (0–1)",
    "EXT_SOURCE_3": "Dış kaynak puanı 3 (0–1)", "DAYS_EMPLOYED": "Başvurudan önceki çalışma süresi (gün, negatif)",
    "DAYS_BIRTH": "Yaş (gün, negatif)", "AMT_GOODS_PRICE": "Kredinin alınacağı malın fiyatı",
    "AMT_CREDIT": "Kredi tutarı", "AMT_ANNUITY": "Yıllık taksit", "AMT_INCOME_TOTAL": "Toplam gelir",
}


def _about():
    try:
        return C.api_get("/about")
    except Exception:
        return None


def _reasons_df(reasons) -> pd.DataFrame:
    if not reasons:
        return pd.DataFrame()
    return pd.DataFrame([{"Neden": r["feature"], "Katkı (log-odds)": r["contribution"],
                          "Başvurunun değeri": r.get("value")} for r in reasons])


def _stage_text(res: dict) -> str:
    e = res["body"]["explanation"]
    s = res["system"]
    if s == "S1":
        return "Açıklama istekte hesaplandı (TreeSHAP, senkron)."
    if s == "S2":
        return "Karar anında döndü; açıklama acil kuyrukta TreeSHAP ile hesaplandı."
    if e["stage"] == "preliminary":
        return (f"Ön açıklama önbellekten (centroid {e.get('centroid_id')}, marj {e.get('centroid_margin')}); "
                "kendi açıklaması arka planda doğrulandı.")
    why = {"miss": "eşik içinde benzer başvuru yok", "gated_by_margin": "benzer başvuru var ama marj kapısından geçmedi",
           "near_boundary": "karar sınırına yakın"}.get(e.get("served_reason"), e.get("served_reason"))
    return f"Ön açıklama sunulamadı ({why}); açıklama S2 gibi acil kuyrukta hesaplandı."


def render():
    st.title("Canlı: aynı başvuru, üç sistem")
    st.caption("Bir test başvurusu üç sisteme gönderilir; karar ve açıklama süreleri yan yana. **Tek istek, gösterim — "
               "ölçüm değil**: yük altındaki süreler *Yük senaryosu* ve *Bulgular* sayfalarında. Gerçek etiket "
               "(temerrüt) gösterilmez: Fast-XAI modeli açıklar, gerçeği değil (K10).")
    hs = C.host_status()
    if hs and hs.get("running"):
        st.warning(f"Yük senaryosu sürüyor ({hs.get('phase')}). Canlı yığını bu sırada kapalı; senaryo bitince "
                   "kendiliğinden açılır.")
    if not C.api_alive():
        st.error(f"API'ye ulaşılamıyor ({C.API_URL}). Yığını açın: `python -m benchmark.site_host up`.")
        return
    about = _about() or {}
    idx_feats = (about.get("index") or {}).get("features") or []

    # ---------------------------------------------------------------- başvuru seçimi
    with st.container(border=True):
        c1, c2, c3 = st.columns([2, 1, 1])
        app_id = c1.text_input("Başvuru kimliği (SK_ID_CURR, test kümesi)", value=st.session_state.get("app_id", ""))
        if c2.button("Rastgele başvuru", use_container_width=True):
            p = C.random_payload()
            st.session_state["app_id"] = str(p["application_id"]) if p else ""
            st.rerun()
        if c3.button("Kimliği yükle", use_container_width=True):
            st.session_state["app_id"] = app_id.strip()
            st.rerun()
        app_id = st.session_state.get("app_id") or app_id
        payload = C.find_payload(app_id) if app_id else None
        if payload is None:
            st.info(f"Test kümesinden bir başvuru seçin (yüklü: {C.tr_num(len(C.payloads()))} başvuru).")
            return
        feats = dict(payload["features"])
        st.markdown(f"**Başvuru {app_id}** · alanların tamamı test kümesinden; aşağıdakiler düzenlenebilir "
                    "(boş = bilinmiyor). Mavi işaretli 6 alan KD-Tree'nin benzerlik uzayı (adım 22, d = 6).")
        edit_cols = idx_feats + [c for c in EDIT_EXTRA if c not in idx_feats]
        cols = st.columns(3)
        edited = []
        for i, f in enumerate(edit_cols):
            orig = feats.get(f)
            label = ("🔵 " if f in idx_feats else "") + f
            v = cols[i % 3].number_input(label, value=None if orig is None else float(orig), help=FIELD_HELP.get(f),
                                         key=f"f_{app_id}_{f}", format="%.6g")
            if (v is None) != (orig is None) or (v is not None and orig is not None and float(v) != float(orig)):
                edited.append(f)
            feats[f] = v
        systems = st.multiselect("Sistemler", ["S3", "S2", "S1"], default=["S3", "S2", "S1"],
                                 format_func=lambda s: C.LABEL[s])
        warm = st.checkbox("Ölçmeden önce ısınma istekleri gönder (önerilen)", value=True,
                           help="Her sisteme başka başvurularla 3 istek; süreleri gösterilmez. Tek ve soğuk bir istek "
                                "bağlantı kurulumunu ve boşta uyuyan işlemcinin uyanmasını ölçer (adım 15 bulgusu).")
        go_btn = st.button("Üç sisteme gönder", type="primary", disabled=not systems)

    if go_btn:
        with st.spinner("Sırayla gönderiliyor; açıklamalar ve S3'ün doğrulaması bekleniyor (Beat 5 sn'de bir sevk eder)…"):
            if warm:
                C.warm_up(systems, app_id)
            # sırayla: bir sistemin işi ötekinin süresini etkilemesin (aynı çekirdekler)
            res = [C.explain_once(feats, s, str(app_id)) for s in systems]
        st.session_state["live_results"] = {"app_id": app_id, "edited": edited, "results": res, "warm": warm}
        for r in res:
            b = r.get("body") or {}
            e = b.get("explanation") or {}
            fin = r.get("final") or {}
            C.log_session({"page": "canli", "system": r["system"], "application_id": app_id,
                           "decision": b.get("decision"), "probability": b.get("probability"),
                           "stage0": e.get("stage"), "served_reason": e.get("served_reason"),
                           "first_ms": round(r.get("first_ms") or 0, 3), "ready_ms": r.get("ready_ms"),
                           "own_ms": r.get("own_ms"), "server_total_ms": (b.get("timings_ms") or {}).get("total"),
                           "treeshap_ms": (b.get("timings_ms") or {}).get("treeshap"),
                           "cache_ms": (b.get("timings_ms") or {}).get("cache"), "was_updated": fin.get("was_updated"),
                           "top1_preliminary": (e.get("top_reasons") or [{}])[0].get("feature"),
                           "top1_own": (fin.get("top_reasons") or e.get("top_reasons") or [{}])[0].get("feature"),
                           "edited_fields": ";".join(edited)})

    lr = st.session_state.get("live_results")
    if not lr or lr["app_id"] != app_id:
        return
    res = [r for r in lr["results"] if "body" in r]
    for r in lr["results"]:
        if "error" in r:
            st.error(f"{C.LABEL[r['system']]}: {r['error']}")
    if not res:
        return
    b0 = res[0]["body"]
    st.subheader(f"Karar: {'REDDEDİLDİ' if b0['decision'] == 'REJECTED' else 'ONAYLANDI'} · "
                 f"P(temerrüt) = {C.tr_num(b0['probability'], 4)}")
    st.caption("Karar üç sistemde aynıdır (aynı XGBoost modeli); sistemler yalnızca açıklamanın NASIL ve NE ZAMAN "
               "hazırlandığında ayrılır." + (f" Düzenlenen alanlar: {', '.join(lr['edited'])}." if lr["edited"] else ""))

    # ---------------------------------------------------------------- süreler (öne çıkan)
    st.markdown("### Süreler (istemci tarafı, ms)")
    rows = []
    for r in res:
        rows.append({"Sistem": C.LABEL[r["system"]], "İlk yanıt (karar)": r["first_ms"],
                     "Açıklama hazır": r["ready_ms"],
                     "Kendi doğrulanmış açıklaması": r["own_ms"] if r["system"] == "S3" else r["ready_ms"],
                     "Sunucu: API içinde": (r["body"].get("timings_ms") or {}).get("total")})
    T = pd.DataFrame(rows)
    fig = go.Figure()
    for col, op in (("İlk yanıt (karar)", 1.0), ("Açıklama hazır", 0.75), ("Kendi doğrulanmış açıklaması", 0.45)):
        fig.add_bar(name=col, x=T["Sistem"], y=T[col], opacity=op,
                    text=[C.ms(v) for v in T[col]], textposition="outside")
    fig.update_layout(barmode="group", yaxis=dict(type="log", dtick=1, title="ms (log)"), height=380,
                      margin=dict(t=30, b=10), legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(T.set_index("Sistem").map(C.ms), use_container_width=True)
    warm_note = ("Ölçümden önce ısınma istekleri gönderildi. " if lr.get("warm") else
                 "Isınma YOK: soğuk istek bağlantı kurulumu ve işlemcinin uyanmasıyla belirgin biçimde yavaştır. ")
    st.caption("Sunucu: API içinde = isteğin API sürecinde geçirdiği süre (önişleme, karar, KD-Tree, S1'de TreeSHAP, kayıt; "
               "ağ ve HTTP hariç). " + warm_note +
               "İlk yanıt: istek gönderildiğinden kararın geldiği ana. Açıklama hazır: kullanıcının bir açıklama "
               "görebildiği an (S3'te ön açıklama varsa ilk yanıtla aynı). Kendi doğrulanmış açıklaması: S3'te "
               "kullanıcının KENDİ TreeSHAP açıklamasının arka planda doğrulanıp yazıldığı an (Beat 5 sn'de bir sevk "
               "eder); S1/S2'de açıklama zaten kendi açıklaması. İstemci süreleri arayüzden API'ye ağ gidiş-dönüşünü ve "
               "yoklama aralığını içerir.")

    # ---------------------------------------------------------------- sistem kartları
    cols = st.columns(len(res))
    for col, r in zip(cols, res):
        b, e = r["body"], r["body"]["explanation"]
        fin = r.get("final") or {}
        with col.container(border=True):
            st.markdown(f"#### :{'blue' if r['system'] == 'S3' else 'orange' if r['system'] == 'S1' else 'gray'}"
                        f"[{C.LABEL[r['system']]}]")
            st.caption(C.DESCRIPTION[r["system"]])
            m1, m2 = st.columns(2)
            m1.metric("İlk yanıt", C.ms(r["first_ms"]))
            m2.metric("Açıklama hazır", C.ms(r["ready_ms"]))
            if r["system"] == "S3":
                st.metric("Kendi doğrulanmış açıklaması", C.ms(r["own_ms"]) if r["own_ms"] else "bekleniyor / zaman aşımı")
            st.write(_stage_text(r))
            if e["stage"] == "preliminary":                       # S3 ön açıklaması (kendi açıklaması aşağıda)
                reasons = e.get("top_reasons")
            else:                                                 # S1: yanıtta; S2 / S3 sunulamayan: acil hattın sonucu
                reasons = fin.get("top_reasons") or e.get("top_reasons")
            st.markdown("**Açıklama (en belirleyici 3 neden)**" + (" — ön açıklama" if e["stage"] == "preliminary" else ""))
            st.dataframe(_reasons_df(reasons), hide_index=True, use_container_width=True)
            if r["system"] == "S3" and e["stage"] == "preliminary" and fin:
                st.markdown("**Kendi doğrulanmış açıklaması**")
                st.dataframe(_reasons_df(fin.get("top_reasons")), hide_index=True, use_container_width=True)
                if fin.get("was_updated"):
                    st.warning("Ana neden değişti: ön açıklama güncellendi (kritik tutarsızlık; ideal sistemde testte %24,5).")
                else:
                    st.success("Ana neden aynı: ön açıklama doğrulandı.")
            with st.expander("Sunucu tarafı süreler", expanded=True):
                tm = dict(b.get("timings_ms") or {})
                names = {"preprocess": "önişleme", "predict": "XGBoost kararı", "cache": "KD-Tree arama + kapı",
                         "treeshap": "TreeSHAP (istekte)", "dedup": "dedup", "store_enqueue": "kayıt + kuyruk",
                         "total": "API toplam"}
                rows = [{"Aşama": names.get(k, k), "ms": v} for k, v in tm.items()]
                if fin.get("timings_ms"):
                    for k, v in fin["timings_ms"].items():
                        rows.append({"Aşama": {"queue_wait": "acil kuyrukta bekleme", "treeshap": "TreeSHAP (worker)"}.get(k, k),
                                     "ms": v})
                if fin.get("verification_timings_ms"):
                    vt = fin["verification_timings_ms"]
                    rows.append({"Aşama": "doğrulama gecikmesi (kayıttan bitişe)", "ms": vt.get("verification_lag")})
                    rows.append({"Aşama": f"TreeSHAP (toplu doğrulama, öğe başına; parti {fin.get('verify_batch_size')})",
                                 "ms": vt.get("treeshap_per_item")})
                st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
            with st.expander("Ham yanıt"):
                st.code(json.dumps({"post": b, "get": fin or None}, indent=1, ensure_ascii=False, default=str)[:6000],
                        language="json")
