"""Açıklama benzerliği metrikleri — spec §7 formülleri (satır bazında, vektörize). TEK tanım yeri.

Çalışan sistem (doğrulama worker'ı, adım 16) ve ölçüm betikleri (benchmark/) aynı fonksiyonları kullanır;
bu yüzden çalışan sistemin parçası olarak app/ altında durur (adım 16'da benchmark/evaluate_metrics.py'den
taşındı; o modül bu adları yeniden dışa aktarır).

Tüm fonksiyonlar (n, d) iki SHAP matrisini satır satır karşılaştırır: a[i] ↔ b[i].
`a` önbellekten gelen (shap_approx), `b` gerçek (shap_true) açıklama olarak düşünülür;
metriklerin hepsi simetriktir.

Sıralama metrikleri |SHAP| üzerinden tanımlıdır: kullanıcıya gösterilen "en belirleyici neden",
yönünden bağımsız olarak katkısı en büyük olan özniteliktir (spec §4 top_reasons).
"""
import numpy as np
from scipy.stats import kendalltau


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    num = (a * b).sum(axis=1)
    den = np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1)
    return np.divide(num, den, out=np.zeros_like(num), where=den > 0)


def rmse(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    d = np.asarray(a, np.float64) - np.asarray(b, np.float64)
    return np.sqrt((d ** 2).mean(axis=1))


def top1_match(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """En belirleyici neden aynı mı? (spec §7 madde 2 — kritik tutarsızlığın tersi)"""
    return np.abs(a).argmax(axis=1) == np.abs(b).argmax(axis=1)


def topk_overlap(a: np.ndarray, b: np.ndarray, k: int = 3) -> np.ndarray:
    """İlk k nedenin küme olarak örtüşme oranı, sıra önemsiz (spec §7 madde 3)."""
    ta = np.argpartition(-np.abs(a), k - 1, axis=1)[:, :k]
    tb = np.argpartition(-np.abs(b), k - 1, axis=1)[:, :k]
    return np.array([len(set(x) & set(y)) / k for x, y in zip(ta, tb)])


def kendall_tau(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """|SHAP| sıralamaları arasındaki Kendall tau (spec §7 madde 4)."""
    out = np.empty(len(a))
    for i in range(len(a)):
        tau, _ = kendalltau(np.abs(a[i]), np.abs(b[i]))
        out[i] = 0.0 if np.isnan(tau) else tau
    return out


def ordered_topk(shap: np.ndarray, k: int) -> np.ndarray:
    """|SHAP|'a göre ilk k özniteliğin SIRALI indeksleri, satır başına."""
    return np.argsort(-np.abs(np.asarray(shap)), axis=1)[:, :k]


def discrepancy(prelim: np.ndarray, true: np.ndarray, k: int = 3) -> dict:
    """İki aşamalı modelin tutarsızlık ölçüleri (spec §4 GET discrepancy, §7 madde 8), satır başına.

    top1_changed       : KRİTİK tutarsızlık — kullanıcıya gösterilen ana neden değişti
    topk_set_changed   : ilk k nedenin kümesi değişti (sıra önemsiz)
    topk_order_changed : ilk k nedenin sırası ya da kümesi değişti (spec'in discrepancy_rate'i)
    Adım 13 (offline_eval) ve adım 16 (doğrulama worker'ı) bu tek tanımı kullanır.
    """
    prelim, true = np.atleast_2d(prelim), np.atleast_2d(true)
    return {
        "top1_changed": ~top1_match(prelim, true),
        "topk_set_changed": topk_overlap(prelim, true, k) < 1.0,
        "topk_order_changed": (ordered_topk(prelim, k) != ordered_topk(true, k)).any(axis=1),
        "cosine": cosine_similarity(prelim, true),
        "kendall_tau": kendall_tau(prelim, true),
        "rmse": rmse(prelim, true),
    }


def all_metrics(a: np.ndarray, b: np.ndarray, k: int = 3, with_kendall: bool = True) -> dict:
    m = {
        "cosine": cosine_similarity(a, b),
        "rmse": rmse(a, b),
        "top1_match": top1_match(a, b),
        f"top{k}_overlap": topk_overlap(a, b, k),
    }
    if with_kendall:
        m["kendall_tau"] = kendall_tau(a, b)
    return m


def summarize(metrics: dict) -> dict:
    """Satır bazındaki metriklerin özeti: ortalama, medyan ve (oran metrikleri için) oran."""
    out = {}
    for name, v in metrics.items():
        v = np.asarray(v, np.float64)
        out[name] = {"mean": round(float(v.mean()), 4), "median": round(float(np.median(v)), 4)}
    out["n"] = int(len(next(iter(metrics.values()))))
    return out
