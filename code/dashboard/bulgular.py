"""Bulgular: seçilmiş görseller + yanında ayrıntılı bulgu metni (K31). Metinler dashboard/findings.yaml'dan."""
import streamlit as st

from dashboard.findings import FIELD_TITLES, figure_path, load_findings


def _item(item: dict):
    st.markdown(f"#### {item['title']}")
    left, right = st.columns([11, 10], gap="large")
    with left:
        for rel in item["figures"]:
            p = figure_path(rel)
            if p.exists():
                st.image(str(p), caption=rel, use_container_width=True)
            else:
                st.warning(f"Görsel bulunamadı: {rel}")
    with right:
        for key, title in FIELD_TITLES:
            txt = str(item.get(key, "")).strip()
            if not txt:
                continue
            if key in ("karar", "kaynak"):
                st.caption(f"**{title}:** {txt}")
            else:
                st.markdown(f"**{title}**")
                st.markdown(txt)
    st.divider()


def render():
    F = load_findings()
    st.title("Bulgular")
    st.caption(F.get("subtitle", ""))
    with st.container(border=True):
        st.markdown("### Özet")
        st.markdown(F["summary"])
    toc = "\n".join(f"{i + 1}. {sec['title']}" for i, sec in enumerate(F["sections"]))
    with st.expander("İçindekiler", expanded=False):
        st.markdown(toc)
    for sec in F["sections"]:
        st.header(sec["title"])
        if sec.get("intro"):
            st.markdown(sec["intro"])
        for item in sec["items"]:
            _item(item)
    st.header("Sınırlılıklar (genel)")
    st.markdown(F["limitations"])
    st.header("Gelecek çalışmalar")
    st.markdown(F["future_work"])
