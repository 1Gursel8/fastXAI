"""Bulgular sayfasının TEK kaynağı (K31): dashboard/findings.yaml — görsel yolu + başlık + ayrıntılı metin.

Her bulgu (item) şu alanları içerir (K31 #2): soru (soru ve neden önemli), yontem (yöntem ve koşullar), bulgu (sayılarla),
beklenti (beklentiyle karşılaştırma), yorum, sinirlilik (sınırlılık; geçersiz / düzeltilen ölçümler), karar (K / D
numaraları), kaynak (ILERLEME adım raporu, results/ klasörü), figures (results/'a göre PNG yolları).
Sayılar adım raporlarının "Öne çıkan bulgular"ı ve results/**/data ile birebir aynıdır; olumsuz bulgular da yazılır (K10).
"""
from pathlib import Path

import yaml

from dashboard import common as C

FILE = Path(__file__).with_name("findings.yaml")
REQUIRED_FIELDS = ("title", "soru", "yontem", "bulgu", "beklenti", "yorum", "sinirlilik", "karar", "kaynak", "figures")
FIELD_TITLES = [("soru", "Soru ve neden önemli"), ("yontem", "Yöntem ve koşullar"), ("bulgu", "Bulgu"),
                ("beklenti", "Beklentiyle karşılaştırma"), ("yorum", "Yorum"),
                ("sinirlilik", "Sınırlılıklar"), ("karar", "İlgili kararlar"), ("kaynak", "Ayrıntı")]


def load_findings(path: Path = FILE) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def figure_path(rel: str) -> Path:
    return C.RESULTS / rel


def missing_images(F: dict) -> list[str]:
    out = []
    for sec in F["sections"]:
        for item in sec["items"]:
            for rel in item.get("figures") or []:
                if not figure_path(rel).exists():
                    out.append(rel)
    return out
