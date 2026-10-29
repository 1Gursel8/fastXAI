"""Adım 24 — Fast-XAI arayüzü (Streamlit; spec §11, K29, K31, K32). Beş sayfa: Canlı · Yük senaryosu · Bulgular ·
Rapor · Hakkında.

    streamlit run dashboard/app.py            # host'ta (code/ klasöründen)
    python -m benchmark.site_host up          # Docker'da: Canlı yığını + arayüz konteyneri (localhost:8501)
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # "dashboard" ve "app" paketleri (code/ kökü)

from dashboard import bulgular, canli, hakkinda, rapor, senaryo  # noqa: E402

st.set_page_config(page_title="Fast-XAI", page_icon="⚡", layout="wide")

pages = [
    st.Page(canli.render, title="Canlı", icon="⚡", url_path="canli", default=True),
    st.Page(senaryo.render, title="Yük senaryosu", icon="📈", url_path="senaryo"),
    st.Page(bulgular.render, title="Bulgular", icon="🔎", url_path="bulgular"),
    st.Page(rapor.render, title="Rapor", icon="🗂️", url_path="rapor"),
    st.Page(hakkinda.render, title="Hakkında", icon="ℹ️", url_path="hakkinda"),
]
with st.sidebar:
    st.markdown("### Fast-XAI")
    st.caption("Kredi kararlarının açıklamasını KD-Tree önbelleği ve iki aşamalı doğrulamayla hızlandıran sistem; "
               "S1 (senkron TreeSHAP) ve S2 (asenkron önbelleksiz) ile karşılaştırma. Bitirme projesi.")
st.navigation(pages).run()
