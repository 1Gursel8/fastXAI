"""Adım 14 — FastAPI uç noktaları (sync mod). Gerçek artifact'lar (model, indeks) gerektirir; yoksa atlanır."""
import math

import numpy as np
import pandas as pd
import pytest

from app.config import load_config

CONFIG = load_config()
ART = CONFIG.path("artifacts_dir")
pytestmark = pytest.mark.skipif(
    not ((ART / "index" / "index_meta.json").exists() and (ART / "reports" / "results_offline_test.csv").exists()),
    reason="Gerçek artifact'lar yok (adım 1–13 çalıştırılmalı)")


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from app.api.main import create_app
    from app.api.service import build_service
    # Adım 14 davranışı (sync + bellek deposu): Redis gerektirmez. async mod: tests/test_async.py
    app = create_app(lambda: build_service(load_config(), explain_mode="sync", result_store="memory"))
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def test_rows():
    """Test kümesinden ham başvuru satırları (API'ye gidecek biçimde) + çevrimdışı sonuçlar."""
    from app.pipeline.data_loading import load_raw
    from app.pipeline.splitting import load_splits
    raw = load_raw(CONFIG)
    test_ids = load_splits(CONFIG)["test"]
    raw = raw[raw["SK_ID_CURR"].isin(test_ids.iloc[:400])].reset_index(drop=True)
    offline = pd.read_csv(ART / "reports" / "results_offline_test.csv").set_index("SK_ID_CURR")
    return raw, offline


def to_payload(row: pd.Series) -> dict:
    feats = {k: (None if (isinstance(v, float) and math.isnan(v)) else (v.item() if hasattr(v, "item") else v))
             for k, v in row.drop(["SK_ID_CURR", "TARGET"]).items()}
    return {"features": feats, "application_id": str(int(row["SK_ID_CURR"]))}


def test_api_matches_offline_evaluation(client, test_rows):
    # API (tekil istek) ile adım 13'ün çevrimdışı toplu değerlendirmesi AYNI sonucu vermeli
    raw, offline = test_rows
    for i in range(200):
        row = raw.iloc[i]
        r = client.post("/predict-and-explain", json=to_payload(row))
        assert r.status_code == 200, r.text
        body = r.json()
        off = offline.loc[int(row["SK_ID_CURR"])]
        assert body["decision"] == off["decision"]
        assert body["probability"] == pytest.approx(off["probability"], abs=1e-6)
        served = body["explanation"]["source"] == "cache"
        assert served == bool(off["is_served"])
        if off["is_hit"]:
            assert body["explanation"]["centroid_id"] == int(off["centroid_id"])
        assert body["explanation"]["tree_kind"] == off["tree_kind"]


def test_served_path_is_preliminary_and_calls_no_treeshap(client, test_rows, monkeypatch):
    # spec §10 test_hit_returns_preliminary_stage + K8 (uçtan uca, HTTP üzerinden)
    raw, offline = test_rows
    svc = client.app.state.service
    sid = offline[offline["is_served"]].index.intersection(raw["SK_ID_CURR"])[0]

    def boom(*a, **k):
        raise AssertionError("served yolunda TreeSHAP çağrıldı")
    monkeypatch.setattr(svc.engine, "explain", boom)
    body = client.post("/predict-and-explain", json=to_payload(raw[raw["SK_ID_CURR"] == sid].iloc[0])).json()
    e = body["explanation"]
    assert e["stage"] == "preliminary" and e["source"] == "cache" and e["is_verified"] is False
    assert len(e["top_reasons"]) == CONFIG.api.top_k and "treeshap" not in body["timings_ms"]


def test_not_served_path_computes_final_synchronously(client, test_rows):
    raw, offline = test_rows
    sid = offline[~offline["is_served"]].index.intersection(raw["SK_ID_CURR"])[0]
    body = client.post("/predict-and-explain", json=to_payload(raw[raw["SK_ID_CURR"] == sid].iloc[0])).json()
    e = body["explanation"]
    assert e["stage"] == "final" and e["source"] == "computed" and e["is_verified"] is True
    assert e["served_reason"] in ("miss", "gated_by_margin") and "treeshap" in body["timings_ms"]


def test_top_reasons_carry_applicants_own_values(client, test_rows):
    raw, _ = test_rows
    row = raw.iloc[0]
    body = client.post("/predict-and-explain", json=to_payload(row)).json()
    for r in body["explanation"]["top_reasons"]:
        assert set(r) == {"feature", "contribution", "value"}
        if r["feature"] in row.index and r["value"] is not None and isinstance(row[r["feature"]], (int, float, np.number)):
            assert r["value"] == pytest.approx(float(row[r["feature"]]), rel=1e-5)


def test_get_explanation_roundtrip_and_404(client, test_rows):
    raw, _ = test_rows
    body = client.post("/predict-and-explain", json=to_payload(raw.iloc[1])).json()
    got = client.get(f"/explanation/{body['request_id']}").json()
    assert got["stage"] == body["explanation"]["stage"]
    assert got["top_reasons"] == body["explanation"]["top_reasons"]
    assert client.get("/explanation/yok-boyle-bir-id").status_code == 404


def test_input_validation(client, test_rows):
    raw, _ = test_rows
    good = to_payload(raw.iloc[0])
    bad = {"features": {**good["features"], "UYDURMA_ALAN": 1}}
    assert client.post("/predict-and-explain", json=bad).status_code == 422
    missing = {"features": {k: v for k, v in good["features"].items() if k != "AMT_CREDIT"}}
    r = client.post("/predict-and-explain", json=missing)
    assert r.status_code == 422 and "AMT_CREDIT" in r.text
    yn = {"features": {**good["features"], "FLAG_OWN_CAR": "EVET"}}
    assert client.post("/predict-and-explain", json=yn).status_code == 422
    num = {"features": {**good["features"], "AMT_CREDIT": "çok"}}
    assert client.post("/predict-and-explain", json=num).status_code == 422


def test_null_values_accepted_as_missing(client, test_rows):
    raw, _ = test_rows
    p = to_payload(raw.iloc[2])
    p["features"]["EXT_SOURCE_1"] = None                      # bilinmeyen değer → NaN (K9)
    assert client.post("/predict-and-explain", json=p).status_code == 200


def test_unseen_category_is_warned_not_rejected(client, test_rows):
    raw, _ = test_rows
    p = to_payload(raw.iloc[3])
    p["features"]["OCCUPATION_TYPE"] = "Astronot"
    body = client.post("/predict-and-explain", json=p).json()
    assert body["warnings"]["unseen_categories"] == {"OCCUPATION_TYPE": 1}


def test_health(client):
    h = client.get("/health").json()
    for k in ("cpu_percent", "ram_mb", "tree_size", "hit_rate", "served_rate", "model_version", "margin_gate"):
        assert k in h
    assert h["tree_size"]["accept"] > 0 and h["requests_total"] > 0


def test_fast_path_matches_pandas_path(client, test_rows):
    # Hızlı numpy yolu, pandas yoluyla BİT DÜZEYİNDE aynı X_model ve X_index üretmeli
    raw, _ = test_rows
    svc = client.app.state.service
    assert svc.fast is not None
    fast = svc.fast
    svc.fast = None
    try:
        slow = [svc.transform_row(to_payload(raw.iloc[i])["features"]) for i in range(len(raw))]
    finally:
        svc.fast = fast
    for i in range(len(raw)):
        f = to_payload(raw.iloc[i])["features"]
        x, xi, unseen = fast.transform(f)
        np.testing.assert_array_equal(x, slow[i][0][0])
        np.testing.assert_array_equal(xi, slow[i][1])
        assert unseen == slow[i][2]


def test_fast_path_edge_cases(client, test_rows):
    # anomali değeri, XNA, null kategori, görülmemiş kategori, null sayısal → pandas yoluyla aynı
    raw, _ = test_rows
    svc = client.app.state.service
    f = to_payload(raw.iloc[5])["features"]
    f.update({"DAYS_EMPLOYED": 365243, "CODE_GENDER": "XNA", "OCCUPATION_TYPE": None,
              "ORGANIZATION_TYPE": "Uzay", "EXT_SOURCE_2": None})
    x, xi, unseen = svc.fast.transform(f)
    fast = svc.fast
    svc.fast = None
    try:
        xs, xis, us = svc.transform_row(f)
    finally:
        svc.fast = fast
    np.testing.assert_array_equal(x, xs[0])
    np.testing.assert_array_equal(xi, xis)
    assert unseen == us == {"ORGANIZATION_TYPE": 1}
