"""Rapor: results/ altındaki BÜTÜN tablo ve grafikler (K19; arşiv sayfası). Anlatı için Bulgular sayfası (K31)."""
import re
from pathlib import Path

import streamlit as st

from dashboard import common as C


def _steps() -> list[Path]:
    if not C.RESULTS.exists():
        return []
    return sorted([p for p in C.RESULTS.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))],
                  key=lambda p: (int(re.findall(r"\d+", p.name)[0]) if re.findall(r"\d+", p.name) else 999, p.name))


def _title(d: Path) -> str:
    f = d / "README.md"
    if f.exists():
        first = f.read_text(encoding="utf-8").splitlines()[0]
        return first.lstrip("# ").strip()
    return d.name


def _subdirs(step: Path) -> list[Path]:
    """Görsel içeren klasörler (figures/ ya da tables/ alt klasörü olanlar), adım kökü dahil."""
    out = []
    for p in [step, *sorted(q for q in step.rglob("*") if q.is_dir())]:
        if p.name in ("figures", "tables", "data", "raw") or "/data/" in str(p):
            continue
        if (p / "figures").is_dir() or (p / "tables").is_dir():
            out.append(p)
    return out


def _readme(d: Path):
    f = d / "README.md"
    if not f.exists():
        return
    txt = f.read_text(encoding="utf-8")
    # göreli bağlantılar arayüzde çalışmaz; metin olarak kalsın
    txt = re.sub(r"\]\((?!http)[^)]*\)", "]", txt)
    with st.expander("Klasörün README'si (her çıktının ne gösterdiği)", expanded=False):
        st.markdown(txt)


def render():
    st.title("Rapor: bütün çıktılar")
    st.caption("`results/` klasöründeki her tablo ve grafik (adım 9–23). Hepsi kayıtlı veriden "
               "`python -m benchmark.generate_reports` ile üretildi (K19). Seçilmiş görseller ve ayrıntılı yorum için "
               "**Bulgular** sayfası.")
    steps = _steps()
    if not steps:
        st.error(f"results/ bulunamadı ({C.RESULTS}).")
        return
    step = st.selectbox("Adım", steps, format_func=_title)
    subs = _subdirs(step)
    if not subs:
        st.info("Bu klasörde görsel yok.")
        return
    sub = st.selectbox("Bölüm", subs, format_func=lambda p: str(p.relative_to(step)) if p != step else "(kök)")
    _readme(sub)
    kinds = [k for k in ("figures", "tables") if (sub / k).is_dir()]
    kind = st.radio("Tür", kinds, horizontal=True, format_func=lambda k: "Grafikler" if k == "figures" else "Tablolar")
    imgs = sorted((sub / kind).glob("*.png"))
    st.caption(f"{len(imgs)} görsel · {sub.relative_to(C.RESULTS)}/{kind}/")
    for i in range(0, len(imgs), 2):
        cols = st.columns(2)
        for col, img in zip(cols, imgs[i:i + 2]):
            col.image(str(img), caption=img.name, use_container_width=True)
