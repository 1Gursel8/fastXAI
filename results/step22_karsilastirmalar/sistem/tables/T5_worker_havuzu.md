<!-- benchmark/generate_reports.py tarafından üretildi; elle düzenlemeyin -->
**Worker havuzu: solo ↔ prefork (3 tekrar ortalaması)**

| Koşul | İstek/sn | Hazır p50 | Hazır p95 | TreeSHAP ort. ms | CPU çekirdek |
|---|---|---|---|---|---|
| S2_prefork_c100 | 582 | 86,06 | 128,0 | 2,305 | 3,39 |
| S2_solo_c100 | 571 | 86,70 | 135,2 | 2,340 | 3,34 |

*Docker Desktop (Linux arm64 VM, 8 CPU, 4 GB; Apple M1) · S2 (her istek acil kuyruğa), kapalı döngü 100 kullanıcı, 6 çekirdek · solo: 4 konteyner × 1 süreç; prefork: 1 konteyner × 4 süreç*
