"""Adım 24 — Sitenin ekran görüntüleri (K31 #3, K32 #4): results/step24_site/.

    .venv/bin/python -m benchmark.site_screenshots [bolum ...]     # bölümler: canli senaryo bulgular rapor hakkinda

Playwright, Mac'te kurulu Google Chrome'u başsız sürer (tarayıcı indirilmez). Arayüz ve Canlı yığını açık olmalı
(`python -m benchmark.site_host up`); senaryo görüntüleri için tamamlanmış bir senaryo gerekir. Her görüntünün ne
gösterdiği ve hangi koşulda alındığı `results/step24_site/screenshots.json`'a yazılır; README buradan üretilir
(`generate_reports step24`).
"""
import json
import sys
import time
from pathlib import Path

from benchmark.report_style import REPO_ROOT, git_info

URL = "http://localhost:8501"
OUT = REPO_ROOT / "results" / "step24_site"
VIEW = {"width": 1600, "height": 1000}
# Canlı sayfa örnekleri (test kümesi, ideal sistemin çevrimdışı sonucuna göre seçildi; gerçek etiket kullanılmadı)
EXAMPLES = [("100006", "onaylanan başvuru; S3'te ön açıklama sunuluyor ve doğrulamada ana neden aynı çıkıyor"),
            ("100019", "reddedilen başvuru; S3'te ön açıklama sunuluyor, doğrulamada ana neden değişiyor (güncelleme)"),
            ("100009", "onaylanan başvuru; S3'te ön açıklama sunulamıyor, açıklama acil kuyrukta hesaplanıyor")]


def _wait_idle(pg, extra_s: float = 1.5, timeout_s: float = 90):
    """Streamlit çalışmayı bitirene kadar bekle (sağ üstteki 'Running' göstergesi)."""
    t0 = time.time()
    pg.wait_for_selector('[data-testid="stApp"]', timeout=30000)
    time.sleep(1.0)
    while time.time() - t0 < timeout_s:
        if pg.locator('[data-testid="stStatusWidget"]').count() == 0:
            break
        time.sleep(0.5)
    time.sleep(extra_s)


def _errors(pg) -> list[str]:
    return [e[:300] for e in pg.locator('[data-testid="stException"]').all_inner_texts()]


class Shooter:
    def __init__(self, pg):
        self.pg, self.items = pg, []
        OUT.mkdir(parents=True, exist_ok=True)
        f = OUT / "screenshots.json"
        self.prev = {d["file"]: d for d in json.loads(f.read_text())["items"]} if f.exists() else {}

    def shot(self, name: str, what: str, full: bool = False, locator=None):
        p = OUT / f"{name}.png"
        if locator is not None:
            locator.screenshot(path=str(p))
        elif full:
            # Streamlit içeriği sayfa yerine iç kapta kaydırır → görüntüleme alanı içerik yüksekliğine büyütülür
            h = self.pg.evaluate("Math.max(...[...document.querySelectorAll('[data-testid=\"stMain\"], "
                                 "[data-testid=\"stMainBlockContainer\"]')].map(e => e.scrollHeight))")
            self.pg.set_viewport_size({"width": VIEW["width"], "height": int(min(max(h + 80, VIEW["height"]), 14000))})
            time.sleep(1.5)
            self.pg.screenshot(path=str(p))
            self.pg.set_viewport_size(VIEW)
            time.sleep(0.5)
        else:
            self.pg.screenshot(path=str(p))
        err = _errors(self.pg)
        self.items.append({"file": p.name, "what": what, "taken_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                           "url": self.pg.url, "errors": err})
        print(f"{p.name}: {what}" + (f"  HATA: {err}" if err else ""), flush=True)

    def save(self):
        merged = {**self.prev, **{d["file"]: d for d in self.items}}
        commit, dirty = git_info()
        (OUT / "screenshots.json").write_text(json.dumps(
            {"git": commit, "dirty": dirty, "url": URL, "viewport": VIEW,
             "items": sorted(merged.values(), key=lambda d: d["file"])}, indent=1, ensure_ascii=False))


def canli(s: Shooter):
    pg = s.pg
    pg.goto(f"{URL}/")                                        # varsayılan sayfa kök adreste
    _wait_idle(pg)
    s.shot("01_canli_bos", "Canlı sayfa açılışta: başvuru seçimi (test kümesinden kimlik ya da rastgele)")
    for i, (app_id, desc) in enumerate(EXAMPLES, start=1):
        box = pg.get_by_label("Başvuru kimliği (SK_ID_CURR, test kümesi)")
        box.fill(app_id)
        pg.get_by_role("button", name="Kimliği yükle").click()
        _wait_idle(pg)
        if i == 1:
            s.shot("02_canli_basvuru", f"Başvuru {app_id} yüklendi: düzenlenebilir alanlar (6 benzerlik özniteliği mavi "
                                       "işaretli) ve sistem seçimi")
        pg.get_by_role("button", name="Üç sisteme gönder").click()
        _wait_idle(pg, extra_s=2.0, timeout_s=120)
        pg.get_by_text("Süreler (istemci tarafı, ms)").evaluate("e => e.scrollIntoView({block: 'start'})")
        time.sleep(1.0)
        s.shot(f"0{2 + i}_canli_sureler_{app_id}", f"Başvuru {app_id} ({desc}): üç sistemin süreleri yan yana "
                                                    "(ilk yanıt, açıklama hazır, kendi doğrulanmış açıklaması)")
        s.shot(f"0{2 + i}_canli_tam_{app_id}", f"Başvuru {app_id}: sayfanın tamamı (sistem kartları, açıklamalar, sunucu "
                                               "tarafı süreler)", full=True)


def senaryo(s: Shooter):
    pg = s.pg
    pg.goto(f"{URL}/senaryo")
    _wait_idle(pg, extra_s=3)
    s.shot("10_senaryo_ust", "Yük senaryosu: iki profil (S1 altı / S1 üstü), çalıştırıcı durumu")
    s.shot("11_senaryo_sonuc_tam", "Son tamamlanan senaryonun sonucu: tepe dönemindeki süreler (p50/p95/p99), özet tablo, "
                                   "zaman serileri", full=True)
    pg.get_by_role("tab", name="Kayıtlı ölçüm (adım 23)").click()
    _wait_idle(pg, extra_s=3)
    s.shot("12_senaryo_kayitli_s1_alti", "Kayıtlı ölçüm (adım 23 tepe-vadi, 3 tekrarın ortancası), S1 altı profil",
           full=True)
    pg.get_by_text("S1 üstü (1.380/sn)").click()
    _wait_idle(pg, extra_s=3)
    s.shot("13_senaryo_kayitli_s1_ustu", "Kayıtlı ölçüm (adım 23 tepe-vadi), S1 üstü profil", full=True)


def senaryo_canli(s: Shooter, profile: str = "s1_alti", wait_running_s: float = 900):
    """Senaryoyu bu betik başlatır ve sürerken canlı ilerlemeyi çeker (D8): tarayıcı ve sayfa senaryodan ÖNCE açılır,
    çekim anında yeni Chrome başlatılmaz (ilk denemede Chrome'un açılışı S3'ün tepe penceresini geçersiz kılmıştı)."""
    from dashboard.common import host_start, host_status
    pg = s.pg
    pg.goto(f"{URL}/senaryo")
    _wait_idle(pg, extra_s=3)
    r = host_start(profile)
    if not r.get("ok"):
        raise RuntimeError(f"senaryo başlamadı: {r}")
    t0 = time.time()
    while time.time() - t0 < wait_running_s:
        h = host_status() or {}
        if h.get("running") and "yük gönderiliyor" in str(h.get("phase")):
            break
        time.sleep(5)
    time.sleep(75)                                            # durgun 30 sn + yükseliş + düz tepenin ortası
    s.shot("14_senaryo_suruyor", f"Senaryo ({profile}) sürerken canlı ilerleme: aşama, acil kuyruk ve bekleyen doğrulamalar "
                                 "(S3, tepe dönemi)")
    pg.goto("about:blank")                                    # sayfa kapanınca arayüz artık yoklamaz
    while (host_status() or {}).get("running"):
        time.sleep(10)


def bulgular(s: Shooter):
    pg = s.pg
    pg.goto(f"{URL}/bulgular")
    _wait_idle(pg, extra_s=4)
    s.shot("20_bulgular_ozet", "Bulgular: özet")
    heads = pg.locator('[data-testid="stHeading"] h2')
    n = heads.count()
    for k in range(n):
        h = heads.nth(k)
        title = h.inner_text().split("\n")[0]
        h.evaluate("e => e.scrollIntoView({block: 'start'})")
        time.sleep(1.0)
        s.shot(f"2{1 + k // 10}{k % 10}_bulgular_bolum{k + 1:02d}", f"Bulgular, bölüm başlığı ve ilk bulgu: {title}")


def rapor(s: Shooter):
    pg = s.pg
    pg.goto(f"{URL}/rapor")
    _wait_idle(pg, extra_s=3)
    s.shot("30_rapor", "Rapor: results/ altındaki bütün tablo ve grafikler (adım ve bölüm seçimi)")


def hakkinda(s: Shooter):
    pg = s.pg
    pg.goto(f"{URL}/hakkinda")
    _wait_idle(pg, extra_s=3)
    s.shot("40_hakkinda", "Hakkında: üç sistem ve çalışan servisten canlı okunan ayarlar (motor, eşikler, kapılar, "
                          "doğrulama, sürümler)", full=True)


SECTIONS = {"canli": canli, "senaryo": senaryo, "senaryo_canli": senaryo_canli, "bulgular": bulgular, "rapor": rapor,
            "hakkinda": hakkinda}


def main(names: list[str]):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport=VIEW, device_scale_factor=1.5, locale="tr-TR")
        s = Shooter(pg)
        try:
            for n in names:
                SECTIONS[n](s)
        finally:
            s.save()
            b.close()
    bad = [d for d in s.items if d["errors"]]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.path.insert(0, str(REPO_ROOT / "code"))
    sys.exit(main(sys.argv[1:] or ["canli", "senaryo", "bulgular", "rapor", "hakkinda"]))
