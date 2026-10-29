"""Adım 24 — results/step24_site/README.md: sitenin ekran görüntüleri (K31 #3) ve arayüzden dışa aktarılan veri.

Kaynak: results/step24_site/screenshots.json (benchmark.site_screenshots yazar) ve data/ (benchmark.site_host export).
Görüntüler kayıtlı veriden değil, çalışan siteden alınır; README yalnızca kayıttan üretilir.
"""
import json

from benchmark.report_style import RESULTS_DIR

STEP = "step24_site"


def step24() -> list:
    d = RESULTS_DIR / STEP
    f = d / "screenshots.json"
    if not f.exists():
        return []
    S = json.loads(f.read_text(encoding="utf-8"))
    lines = ["# Adım 24 — Arayüzün (Streamlit) ekran görüntüleri", "",
             "Kararlar: ILERLEME.md → K29, K31, K32 ve mdDosyalari/verilenKararlarAdim24.md. Görüntüler çalışan siteden "
             "`python -m benchmark.site_screenshots` ile alındı (Playwright + Mac'teki Chrome, başsız; görüntüleme alanı "
             f"{S['viewport']['width']}×{S['viewport']['height']}, ölçek 1,5). Site: Canlı yığını (S3 yapılandırması + "
             "istek başına sistem) + arayüz konteyneri (`python -m benchmark.site_host up`). Commit: "
             f"`{S.get('git')}`{' (commit edilmemiş değişiklik vardı)' if S.get('dirty') else ''}.", "",
             "**Canlı sayfa süreleri gösterimdir, ölçüm değil** (tek istek, ısınma istekleriyle). Yük altındaki ölçümler "
             "adım 22–23'te (`results/step22_karsilastirmalar/`, `results/step23_uctan_uca/`).", "",
             "| Dosya | Ne gösteriyor | Alındığı an |", "|---|---|---|"]
    for it in S["items"]:
        err = " ⚠️ sayfada hata" if it.get("errors") else ""
        lines.append(f"| `{it['file']}` | {it['what']}{err} | {it['taken_at']} |")
    data = d / "data"
    if data.exists():
        lines += ["", "## Veri (`data/`)", "",
                  "| Dosya | İçerik |", "|---|---|"]
        for p in sorted(data.rglob("*")):
            if p.is_file():
                rel = p.relative_to(data)
                what = ("Arayüz oturum kaydı (K19 §4): her Canlı gönderimi, sistem, süreler, ilk ana neden" if p.name.startswith("step24_ui_session")
                        else "Yük senaryosunun sistem özeti (süreler p50/p95/p99, hata, CPU, bellek)" if p.name.endswith("summary.json")
                        else "Yük senaryosunun saniyelik serisi" if p.name.endswith("seconds.csv")
                        else "Senaryonun ham veri klasörü (~/fastxai_raw.noindex/step24/senaryo/)" if p.name == "KAYNAK.txt"
                        else "")
                lines.append(f"| `{rel}` | {what} |")
    rows = []
    for prof, lab in (("s1_alti", "S1 altı (840/sn)"), ("s1_ustu", "S1 üstü (1.380/sn)")):
        for sysn, sl in (("S3api4", "S3 Fast-XAI"), ("S2api4", "S2 asenkron önbelleksiz"), ("S1", "S1 senkron saf TreeSHAP")):
            f = data / f"senaryo_{prof}" / f"{sysn}_summary.json" if data.exists() else None
            if f is None or not f.exists():
                continue
            m = json.loads(f.read_text())
            fmt = lambda v: "—" if v is None else (f"{v / 1e3:,.1f} sn" if v >= 10_000 else f"{v:,.1f} ms").replace(",", "X").replace(".", ",").replace("X", ".")  # noqa: E731
            rows.append(f"| {lab} | {sl} | {fmt(m.get('first_peak_p95'))} | {fmt(m.get('ready_peak_p95'))} | "
                        f"{fmt(m.get('own_peak_p95'))} | {m.get('n_http_errors')} | "
                        f"{'geçerli' if m.get('valid_protocol') else 'GEÇERSİZ'} |")
    if rows:
        lines += ["", "## Yük senaryosu sonucu (gösterim; tek koşum, tepe dönemi p95)", "",
                  "| Profil | Sistem | İlk yanıt | Açıklama hazır | Kendi açıklaması | Hata | Protokol |",
                  "|---|---|---|---|---|---|---|", *rows, "",
                  "Aşırı yükte (S1 üstü) S1 ve S2'nin koşumları protokole göre geçersiz: sistem kırılınca istemcinin "
                  "zamanlaması bozulur (adım 23 D15). İlk S1 altı koşumu ekran görüntüsü alma işi yüzünden geçersizdi ve "
                  "yeniden koşuldu (verilenKararlarAdim24 D8)."]
    out = d / "README.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    from benchmark.generate_reports import _results_index
    _results_index()
    return [out]
