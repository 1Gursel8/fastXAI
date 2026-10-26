"""Rapor görselleri: Türkçe sayı biçimi, tablo PNG'si, adım üreticileri (veri varsa) ve ölçüm koşulu kaydı."""
import pytest

from benchmark import report_style as rs


def test_turkish_number_format():
    assert rs.tr(24.77) == "24,8" and rs.tr(0.718, 3) == "0,718"
    assert rs.tr_int(1389) == "1.389" and rs.tr_int(3000) == "3.000"


def test_axis_ticks_keep_needed_digits():
    # F6'da bulunan kusur: sabit tek hane 0,25'i "0,2" gösteriyordu
    assert rs._tick(0.25) == "0,25" and rs._tick(0.75) == "0,75"
    assert rs._tick(1.0) == "1" and rs._tick(1500) == "1.500" and rs._tick(1.5) == "1,5"


def test_table_png_and_md(tmp_path):
    d = {"tables": tmp_path}
    paths = rs.table([["Tümü", "1.389", "%24,8"], ["Satır\nikinci", "2", "%1,0"]], ["Grup", "n", "Oran"], d,
                     "T_deneme", "Deneme tablosu", "not")
    assert all(p.exists() and p.stat().st_size > 0 for p in paths)
    md = paths[1].read_text(encoding="utf-8")
    assert "| Grup | n | Oran |" in md and "Satır ikinci" in md
    # çok satırlı başlık tek satıra iner (adım 20'de bulunan hata: başlıktaki "\n" tabloyu bozuyordu)
    paths = rs.table([["a", "1"]], ["Uzun\nbaşlık", "n"], d, "T_deneme2", "Başlık testi")
    assert "| Uzun başlık | n |" in paths[1].read_text(encoding="utf-8")


def test_step16_report_regenerates_from_data():
    data = rs.RESULTS_DIR / "step16_iki_asamali_model" / "data" / "step16_verification.json"
    if not data.exists():
        pytest.skip("adım 16 verisi yok (benchmark.verification_check çalıştırılmalı)")
    from benchmark.generate_reports import step16
    out = step16()
    assert len([p for p in out if p.suffix == ".png"]) == 16          # 9 grafik + 7 tablo
    assert all(p.exists() for p in out)


@pytest.mark.parametrize("step,slug,n_png", [("step09", "step09_hipotez_testi", 12), ("step13", "step13_cevrimdisi_dogruluk", 14),
                                             ("step15", "step15_asenkron_mimari", 14)])
def test_early_step_reports_regenerate(step, slug, n_png):
    if not (rs.RESULTS_DIR / slug / "data").exists():
        pytest.skip(f"{slug} verisi yok")
    from benchmark.generate_reports import REPORTS
    out = REPORTS[step]()
    assert len([p for p in out if p.suffix == ".png"]) == n_png and all(p.exists() for p in out)
    assert (rs.RESULTS_DIR / slug / "README.md").exists()


def test_step17_report_regenerates_from_data():
    data = rs.RESULTS_DIR / "step17_beat_sevkiyat" / "data"
    if not (data / "step17_dispatch.json").exists() or not (data / "step17_overload.json").exists():
        pytest.skip("adım 17 verisi yok (benchmark.dispatch_check çalıştırılmalı)")
    from benchmark.generate_reports import REPORTS
    out = REPORTS["step17"]()
    assert len([p for p in out if p.suffix == ".png"]) == 18          # 10 grafik + 8 tablo
    assert all(p.exists() for p in out)
    assert (rs.RESULTS_DIR / "step17_beat_sevkiyat" / "README.md").exists()


def test_git_info_sees_uncommitted_changes_from_code_dir(monkeypatch):
    # adım 17'de bulunan hata: code/ içinden "git status -- code" boş dönüyordu
    import shutil
    import subprocess
    if shutil.which("git") is None:                       # Docker imajında git yok (adım 21)
        pytest.skip("git yok")
    monkeypatch.delenv("FASTXAI_GIT_COMMIT", raising=False)   # Docker'da host'un geçirdiği değer bu testi atlatmasın
    monkeypatch.chdir(rs.REPO_ROOT / "code")
    commit, dirty = rs.git_info()
    if commit is None:
        pytest.skip("git yok")
    expected = bool(subprocess.run(["git", "status", "--porcelain", "--", "."], cwd=rs.REPO_ROOT / "code",
                                   capture_output=True, text=True).stdout.strip())   # code/ için bağımsız yol
    assert dirty == expected


def test_step18_report_regenerates_from_data():
    if not (rs.RESULTS_DIR / "step18_cpp_kdtree" / "data" / "step18_cpp.json").exists():
        pytest.skip("adım 18 verisi yok (benchmark.cpp_check çalıştırılmalı)")
    from benchmark.generate_reports import REPORTS
    out = REPORTS["step18"]()
    assert len([p for p in out if p.suffix == ".png"]) == 15          # 7 grafik + 8 tablo
    assert all(p.exists() for p in out)


def test_step19_report_regenerates_from_data():
    if not (rs.RESULTS_DIR / "step19_motor_karsilastirma" / "data" / "step19_engines.json").exists():
        pytest.skip("adım 19 verisi yok (benchmark.engine_compare çalıştırılmalı)")
    from benchmark.generate_reports import REPORTS
    out = REPORTS["step19"]()
    assert len([p for p in out if p.suffix == ".png"]) == 16          # 8 grafik + 8 tablo
    assert all(p.exists() for p in out)


def test_config_engine_matches_step19_selection():
    """config.yaml'daki motor ve leaf_size, adım 19'un val seçimiyle aynı (kapı seçimindeki denetimin karşılığı)."""
    import json
    p = rs.RESULTS_DIR / "step19_motor_karsilastirma" / "data" / "step19_engines.json"
    p22 = rs.RESULTS_DIR / "step22_karsilastirmalar" / "motor_tekrari" / "data" / "step19_engines.json"
    if p22.exists():          # adım 22: indeks değişti → K24 tekrarı geçerli seçim (verilenKararlarAdim22 D8)
        p = p22
    if not p.exists():
        pytest.skip("adım 19 verisi yok")
    from app.config import load_config
    sel, cfg = json.loads(p.read_text())["selection"], load_config()
    assert cfg.engine.selected == sel["winner"] and cfg.kdtree.leaf_size == sel["leaf_size"]


def test_step20_report_regenerates_from_data():
    if not (rs.RESULTS_DIR / "step20_esik_optimizasyonu" / "data" / "step20_threshold.json").exists():
        pytest.skip("adım 20 verisi yok (benchmark.threshold_search çalıştırılmalı)")
    from benchmark.generate_reports import REPORTS
    out = REPORTS["step20"]()
    d = rs.RESULTS_DIR / "step20_esik_optimizasyonu"
    extra = 1 + ((d / "data" / "step20_dynamic_check.json").exists()) \
        + 2 * ((d / "motor_tekrari" / "data" / "step19_engines.json").exists())
    assert len([p for p in out if p.suffix == ".png"]) == 17 + extra  # 9 grafik + 9 tablo (+ dinamik yol, motor tekrarı)
    assert all(p.exists() for p in out)


def test_config_thresholds_match_step20_selection():
    """Adım 20'nin seçimi: adım 22'de ideal yapılandırma kurulduktan sonra config ADIM 22 seçimini taşır (aşağıdaki
    test); adım 20'nin değerleri yedekte (artifacts/step22/backup_adim20/config.yaml) ve step20_threshold.json'da."""
    import json

    from app.config import load_config
    p = rs.RESULTS_DIR / "step20_esik_optimizasyonu" / "data" / "step20_threshold.json"
    if not p.exists():
        pytest.skip("adım 20 verisi yok")
    if (rs.RESULTS_DIR / "step22_karsilastirmalar" / "ideal_secim" / "data" / "step22_ideal_selection.json").exists():
        pytest.skip("adım 22 ideal yapılandırması kurulu (test_config_matches_step22_ideal)")
    want = json.loads(p.read_text())["config_values"]
    cfg = load_config()
    for key, v in want.items():
        sec, name = key.split(".")
        assert getattr(getattr(cfg, sec), name) == v, key


def test_config_matches_step22_ideal():
    """config.yaml, adım 22'nin val'de seçtiği ideal yapılandırmayı taşıyor (K27 #1; K15/K24/K25 denetiminin karşılığı)."""
    import json

    from app.config import load_config
    p = rs.RESULTS_DIR / "step22_karsilastirmalar" / "ideal_secim" / "data" / "step22_ideal_selection.json"
    if not p.exists():
        pytest.skip("adım 22 seçimi yok")
    ideal = json.loads(p.read_text())["ideal"]
    cfg, s = load_config(), ideal["spec"]
    assert cfg.feature_selection.max_features == ideal["d"]
    assert cfg.clustering.threshold_scale == s["scale"]
    for k in ("accept", "reject"):
        assert getattr(cfg.kdtree, f"threshold_normalized_{k}") == ideal["t_norm"][k]
        assert getattr(cfg.cache, f"margin_gate_{k}") == ideal["gates"][k]
    assert cfg.cache.margin_gate_rule == s["rule"] and cfg.cache.boundary_gate == s["boundary"]
    assert cfg.centroid_pool.expand_reject == (s["pool"] in ("reject", "both"))
    assert cfg.centroid_pool.expand_accept == (s["pool"] in ("accept", "both"))
    assert cfg.verification.verification_rate == 1.0 and cfg.engine.selected == "cpp_custom"


def test_step_dirs_reads_arm_at_call_time(monkeypatch, tmp_path):
    """Adım 21'de bulunan hata: kol (FASTXAI_RESULTS_ARM) modül içe aktarıldıktan SONRA ayarlanınca step_dirs onu
    görmüyordu; çıktılar kol klasörü olmadan yazılıyordu."""
    monkeypatch.setattr(rs, "RESULTS_DIR", tmp_path)
    monkeypatch.setenv("FASTXAI_RESULTS_ARM", "motor_scipy/indeks_t015")
    assert rs.step_dirs("stepX")["data"] == tmp_path / "stepX" / "motor_scipy" / "indeks_t015" / "data"
    assert rs.alternate_layout()
    monkeypatch.delenv("FASTXAI_RESULTS_ARM")
    assert rs.step_dirs("stepX")["data"] == tmp_path / "stepX" / "data"
