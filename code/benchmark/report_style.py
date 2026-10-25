"""Rapor görselleri için ortak stil ve kayıt yardımcıları (adım 16'dan itibaren bütün adımlar).

Bütün rapor çıktıları depo kökündeki results/ klasörüne gider (kullanıcı kararı, adım 16):
  results/stepNN_<konu>/figures/*.png   grafikler (rapora girecek görseller)
  results/stepNN_<konu>/tables/*.png    tablolar (görsel) + aynı tablonun .md hâli
  results/stepNN_<konu>/data/*.csv|json satır düzeyinde veri + koşullar (görseller yalnızca bundan üretilir)
  results/stepNN_<konu>/README.md       her çıktının ne gösterdiği ve rapordaki önerilen kullanımı

Görsel kuralları (dataviz rehberi): renk kimlik içindir ve sabit sırayla atanır; tek y ekseni (çift eksen
yok); ince işaretler, ızgara ve eksenler arka planda; ≥ 2 seride gösterge; yazılar seri renginde değil;
sayılar Türkçe ondalık virgülüyle. Palet doğrulandı (validate_palette.js, açık mod, tüm çiftler: GEÇTİ;
3. dilim açık zeminde 3:1'in altında → kullanıldığı yerde değerler doğrudan etiketlenir).
"""
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
# Adım 21 (Docker): ölçümler aynı betiklerle ama AYRI klasöre yazılır (K23). FASTXAI_RESULTS_DIR kökü değiştirir
# (ör. results/step21-docker), FASTXAI_RESULTS_ARM adım klasörünün altına kol klasörü ekler (ör.
# motor_scipy/indeks_t015) → results/step21-docker/<adım>/<kol>/{data,figures,tables}. Yerelde ikisi de boş.
RESULTS_DIR = Path(os.environ.get("FASTXAI_RESULTS_DIR") or REPO_ROOT / "results")


def results_arm() -> str:
    """Kol klasörü HER ÇAĞRIDA ortamdan okunur: modül, kol ayarlanmadan önce içe aktarılmış olabilir (adım 21'de
    bulunan hata: docker_suite'in toplama adımı kolu görmüyordu)."""
    return os.environ.get("FASTXAI_RESULTS_ARM", "")

# Kategorik dilimler — sabit sıra (renk varlığı izler, sırayı değil)
SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]     # 1: Fast-XAI / canlı · 2: karşılaştırma / çevrimdışı · 3: üçüncü
NEUTRAL = "#8a8984"                             # referans çizgileri, hedefler
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e6e5e1"
SURFACE = "#fcfcfb"
SEQ_BLUE = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]


def apply_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
        "axes.labelsize": 10, "axes.labelcolor": TEXT_2, "axes.edgecolor": GRID, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "grid.linestyle": "-",
        "xtick.color": TEXT_2, "ytick.color": TEXT_2, "xtick.major.size": 0, "ytick.major.size": 0,
        "legend.frameon": False, "legend.fontsize": 9, "lines.linewidth": 2,
        "axes.formatter.use_locale": False,
    })


def tr(v: float, digits: int = 1) -> str:
    """Türkçe ondalık virgül: 24.77 → '24,8'."""
    return f"{v:.{digits}f}".replace(".", ",")


def tr_int(n: int) -> str:
    """Binlik ayırıcı nokta: 1389 → '1.389'."""
    return f"{n:,}".replace(",", ".")


def _tick(v: float) -> str:
    """Eksen değeri: gereken kadar hane (0,25 → '0,25'; 10 → '10'), binlik ayırıcı nokta, ondalık virgül.
    Sabit hane sayısı KULLANILMAZ: 0,25'i '0,2' diye yuvarlamak noktaları eksenle uyumsuz gösterir."""
    if abs(v - round(v)) < 1e-9:
        return tr_int(int(round(v)))
    return f"{v:.6g}".replace(".", ",")


def tr_axis(ax, axis: str = "y", digits: int | None = None, suffix: str = "") -> None:
    fmt = FuncFormatter(lambda v, _: f"{_tick(v)}{suffix}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def git_info() -> tuple:
    """(kısa commit, code/ altında commit'lenmemiş değişiklik var mı) — ölçüm koşullarına yazılır.

    git, depo kökünde (-C) çalıştırılır: betikler code/ içinden çağrıldığında "-- code" yolu code/code'u
    arıyor ve değişiklik olsa da boş dönüyordu (adım 17'de bulunan hata; adım 16 betiğinde de vardı).
    """
    import subprocess
    if os.environ.get("FASTXAI_GIT_COMMIT"):     # Docker (adım 21): konteynerde .git yok; host yöneticisi geçirir
        return os.environ["FASTXAI_GIT_COMMIT"], os.environ.get("FASTXAI_GIT_DIRTY") == "1"
    try:
        run = lambda *a: subprocess.run(["git", "-C", str(REPO_ROOT), *a], capture_output=True,  # noqa: E731
                                        text=True, check=True).stdout.strip()
        return run("rev-parse", "--short", "HEAD"), bool(run("status", "--porcelain", "--", "code"))
    except Exception:
        return None, None


def alternate_layout() -> bool:
    """Docker düzeni (adım 21) etkin mi? Etkinse results/README.md dizini yeniden yazılmaz."""
    return bool(os.environ.get("FASTXAI_RESULTS_DIR") or results_arm())


def step_dirs(step_slug: str) -> dict:
    arm = results_arm()
    base = RESULTS_DIR / step_slug / arm if arm else RESULTS_DIR / step_slug
    out = {"base": base, "figures": base / "figures", "tables": base / "tables", "data": base / "data"}
    for p in out.values():
        p.mkdir(parents=True, exist_ok=True)
    return out


def env_note() -> str:
    """Docker düzeninde (adım 21) her görselin koşul satırına eklenen ortam bilgisi; yerelde boş."""
    arm = results_arm()
    if not arm:
        return ""
    return f" · ORTAM: Docker (Linux arm64 VM, 8 CPU, 4 GB; Apple M1 üzerinde) · kol: {arm}"


def src_note(step_slug: str, files: str = "") -> str:
    """Grafik/tablo kaynak notu: verinin depo köküne göre gerçek yolu (Docker kolunda da doğru yolu gösterir)."""
    d = step_dirs(step_slug)["data"]
    try:
        rel = d.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        rel = d.as_posix()
    return f"Kaynak: {rel}/{files}"


def wrap(text: str, fig_width_in: float, fontsize: float) -> str:
    """Metni şekil genişliğine sığacak satırlara böler (taşan alt başlık / kaynak satırı olmasın)."""
    import textwrap
    chars = max(40, int(fig_width_in * 72 / (fontsize * 0.56)) - 4)
    return "\n".join(textwrap.wrap(text, chars, break_long_words=False, break_on_hyphens=False))


def finish(fig, path: Path, title: str, subtitle: str | None = None, source: str | None = None) -> Path:
    """Başlık (sorunun kendisi), alt başlık (koşullar), kaynak notu; 200 dpi PNG."""
    w, h = fig.get_size_inches()                      # boşluklar inç cinsinden: yükseklikten bağımsız
    if env_note():
        subtitle = (subtitle or "") + env_note()
    fig.text(0.01, 1 - 0.08 / h, title, ha="left", va="top", fontsize=12.5, fontweight="bold", color=TEXT)
    head = 0.42
    if subtitle:
        sub = wrap(subtitle, w, 9)
        fig.text(0.01, 1 - 0.40 / h, sub, ha="left", va="top", fontsize=9, color=TEXT_2, linespacing=1.3)
        head = 0.68 + 0.17 * sub.count("\n")
    foot = 0.0
    if source:
        src = wrap(source, w, 7.5)
        fig.text(0.01, 0.06 / h, src, ha="left", va="bottom", fontsize=7.5, color=TEXT_2, linespacing=1.3)
        foot = 0.28 + 0.14 * src.count("\n")
    fig.tight_layout(rect=(0, foot / h, 1, 1 - head / h))
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def table_png(rows: list[list], header: list[str], path: Path, title: str, note: str | None = None,
              col_widths: list[float] | None = None, align: list[str] | None = None,
              highlight_rows: list[int] | None = None) -> Path:
    """Tabloyu rapora konacak bir PNG olarak çizer (başlık satırı koyu, satırlar arası ince çizgi)."""
    n_rows, n_cols = len(rows), len(header)
    col_widths = col_widths or [1.0] * n_cols
    total_w = sum(col_widths)
    fig_w = max(6.0, 1.15 * total_w)
    line_h = 0.36
    max_lines = [max(str(c).count("\n") + 1 for c in r) for r in rows]
    if note:                                            # uzun not sayfadan taşmasın (adım 17'de bulundu)
        note = wrap(note, fig_w, 7.5)
    note_h = (0.22 + 0.14 * (note.count("\n") + 1)) if note else 0
    fig_h = 0.9 + line_h * (1.3 + sum(max_lines)) + note_h
    fig = plt.figure(figsize=(fig_w, fig_h))
    ax = fig.add_axes([0.01, 0.02 + note_h / fig_h, 0.98, 1 - (0.75 / fig_h) - note_h / fig_h])
    ax.axis("off")
    align = align or (["left"] + ["right"] * (n_cols - 1))
    xs, x = [], 0.0
    for w in col_widths:
        xs.append(x)
        x += w / total_w
    units = 1.3 + sum(max_lines)
    y = 1.0

    def cell_x(j):
        return xs[j] + (0.008 if align[j] == "left" else col_widths[j] / total_w - 0.008)

    hh = 1.3 / units
    for j, h in enumerate(header):
        ax.text(cell_x(j), y - hh / 2, h, ha=align[j], va="center", fontsize=9, fontweight="bold", color=TEXT,
                transform=ax.transAxes)
    y -= hh
    ax.plot([0, 1], [y, y], color=TEXT_2, lw=0.9, transform=ax.transAxes, clip_on=False)
    for i, r in enumerate(rows):
        rh = max_lines[i] / units
        if highlight_rows and i in highlight_rows:
            ax.add_patch(plt.Rectangle((0, y - rh), 1, rh, transform=ax.transAxes, color="#eef4fc", lw=0))
        for j, c in enumerate(r):
            ax.text(cell_x(j), y - rh / 2, str(c), ha=align[j], va="center", fontsize=9, color=TEXT,
                    transform=ax.transAxes, linespacing=1.25)
        y -= rh
        ax.plot([0, 1], [y, y], color=GRID, lw=0.7, transform=ax.transAxes, clip_on=False)
    fig.text(0.01, 1 - 0.18 / fig_h, title, ha="left", va="top", fontsize=11.5, fontweight="bold", color=TEXT)
    if note:
        fig.text(0.01, 0.06 / fig_h, note, ha="left", va="bottom", fontsize=7.5, color=TEXT_2, linespacing=1.3)
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def table_md(rows: list[list], header: list[str], path: Path, title: str, note: str | None = None) -> Path:
    lines = ["<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->", f"**{title}**", "",
             "| " + " | ".join(str(h).replace("\n", " ") for h in header) + " |", "|" + "---|" * len(header)]
    # başlıktaki satır sonu Markdown tablosunu bozuyordu (adım 20'de bulundu; adım 9–19'un 21 tablosunda da vardı)
    lines += ["| " + " | ".join(str(c).replace("\n", " ") for c in r) + " |" for r in rows]
    if note:
        lines += ["", f"*{note}*"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def table(rows, header, dirs: dict, name: str, title: str, note: str | None = None, **kw) -> list[Path]:
    """Aynı tabloyu hem PNG (rapor) hem Markdown (belgeler) olarak yazar."""
    if env_note():
        note = (note or "") + env_note()
    return [table_png(rows, header, dirs["tables"] / f"{name}.png", title, note, **kw),
            table_md(rows, header, dirs["tables"] / f"{name}.md", title, note)]
