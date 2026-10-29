"""Adım 14–15 — FastAPI uygulaması (spec §4 API sözleşmesi).

Çalıştırma:  .venv/bin/uvicorn app.api.main:app --port 8000
Servis (model, indeks, TreeSHAP motoru) uygulama açılırken bir kez yüklenir.
async modda (varsayılan) iki yerel Redis ve acil kuyruk worker'ı çalışıyor olmalı (README).
"""
import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.api.service import BackendUnavailable, InputError, build_service

log = logging.getLogger(__name__)


class PredictRequest(BaseModel):
    features: dict[str, Any] = Field(..., description="Ham başvuru alanları (application_train sütunları; "
                                                      "SK_ID_CURR ve TARGET hariç). Bilinmeyen değer: null.")
    application_id: str | None = Field(None, description="İzleme için isteğe bağlı başvuru kimliği")
    system: str | None = Field(None, description="Adım 24 (yalnızca api.allow_system_override açıkken): S1 senkron saf "
                                                 "TreeSHAP, S2 asenkron önbelleksiz, S3 Fast-XAI. Boş: servisin kendi modu.")


def create_app(service_factory=build_service) -> FastAPI:
    """service_factory: testlerde farklı yapılandırmayla (ör. sync + memory) servis kurmak için."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.service = service_factory()
        yield

    app = FastAPI(title="Fast-XAI", version="0.2.0", lifespan=lifespan)

    @app.post("/predict-and-explain")
    def predict_and_explain(req: PredictRequest) -> dict:
        # "def" (async değil): FastAPI bunu iş parçacığı havuzunda çalıştırır; CPU işi olay döngüsünü bloklamaz
        try:
            return app.state.service.predict_and_explain(req.features, req.application_id, system=req.system)
        except InputError as e:
            raise HTTPException(status_code=422, detail=str(e))
        except BackendUnavailable as e:
            raise HTTPException(status_code=503, detail=str(e))

    @app.get("/explanation/{request_id}")
    def get_explanation(request_id: str) -> dict:
        try:
            out = app.state.service.get_explanation(request_id)
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"sonuç deposu erişilemiyor: {e}")
        if out is None:
            raise HTTPException(status_code=404, detail="request_id bulunamadı")
        return out

    @app.get("/health")
    def health() -> dict:
        return app.state.service.health()

    @app.get("/about")
    def about() -> dict:
        """Adım 24 "Hakkında" (K23 #6): etkin ayarlar ve sürümler, çalışan servisten canlı."""
        return app.state.service.about()

    return app


app = create_app()
