"""Yük ölçümlerinin ortak geçerlilik ölçütleri (adım 21'de eklendi, kullanıcı kararı; adım 22–23'te zorunlu).

Adım 17 protokolü (soğuma, boşta CPU kapısı, dış CPU sınırı, uyku boşluğu) dış yükü yakalıyor ama ortamın KENDİ
geçici yavaşlamalarını yakalamıyor: Docker'da (adım 21) bazı koşumlarda bütün sistem ~%8 yavaşladı (acil worker'ın
TreeSHAP süresi 2,03 → 2,20 ms; istemci zaman çizelgesinin ~80–90 ms gerisine düştü), host'ta dış yük yokken. Sistem
kapasite sınırında çalışınca bu küçük yavaşlama kuyruğu katlıyor. Yakalamak için iki ölçüt:

  1. istemci gecikmesi: tepe döneminde gönderim zamanı − planlanan zaman ortalaması > benchmark.protocol.lateness_max_ms
  2. hız kayması: tepe dönemindeki acil TreeSHAP ortalaması, aynı işin İLK geçerli koşumundakinden
     benchmark.protocol.treeshap_max_drift (oran) fazla yavaş

Sınırı aşan koşum geçersiz sayılır ve (dış CPU kuralı gibi) bir kez tekrarlanır. macOS'ta süreçleri çekirdeğe
sabitlemek ya da Docker VM'nin zamanlamasını kontrol etmek mümkün olmadığı için yavaşlamayı ÖNLEMEK değil YAKALAMAK
hedeflenir.
"""
import numpy as np
import pandas as pd


def peak_lateness_ms(requests: pd.DataFrame, phase: str = "tepe") -> float:
    r = requests[requests["phase"] == phase] if "phase" in requests else requests
    if not len(r):
        return 0.0
    return float(((r["sent_t"] - r["sched_t"]) * 1e3).clip(lower=0).mean())


def peak_treeshap_ms(requests: pd.DataFrame, phase: str = "tepe") -> float | None:
    r = requests[(requests["phase"] == phase) & (~requests["served"].astype(bool))] if "phase" in requests else requests
    v = r["urgent_treeshap_ms"].dropna() if "urgent_treeshap_ms" in r else pd.Series(dtype=float)
    return float(v.mean()) if len(v) else None


def check(requests: pd.DataFrame, reference_treeshap_ms: float | None, protocol) -> dict:
    """Koşumun iki ölçütle geçerliliği. reference: aynı işin ilk geçerli koşumunun tepe TreeSHAP ortalaması (None →
    bu koşum referans olur; hız kayması denetlenmez)."""
    late = peak_lateness_ms(requests)
    ts = peak_treeshap_ms(requests)
    drift = None if (ts is None or not reference_treeshap_ms) else ts / reference_treeshap_ms - 1.0
    ok_late = late <= protocol.lateness_max_ms
    ok_drift = drift is None or drift <= protocol.treeshap_max_drift
    return {"peak_lateness_ms": round(late, 2), "peak_treeshap_ms": None if ts is None else round(ts, 4),
            "treeshap_drift": None if drift is None else round(drift, 4), "ok_lateness": bool(ok_late),
            "ok_treeshap_drift": bool(ok_drift), "valid": bool(ok_late and ok_drift)}


def retro_flags(requests: pd.DataFrame, protocol) -> pd.DataFrame:
    """Kayıtlı bir ölçüme ölçütleri GERİYE DÖNÜK uygular (referans: ilk koşum)."""
    rows, ref = [], None
    for run, g in requests.groupby("run"):
        c = check(g, ref, protocol)
        if ref is None and c["peak_treeshap_ms"] is not None:
            ref = c["peak_treeshap_ms"]
        rows.append({"run": int(run), "condition": g["condition"].iloc[0], **c})
    return pd.DataFrame(rows)


__all__ = ["peak_lateness_ms", "peak_treeshap_ms", "check", "retro_flags", "np"]
