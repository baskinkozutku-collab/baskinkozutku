"""
/api/simulate endpoint'i.
Screenshot + MapData alır, vision analizi yapar, UE'ye gönderir.
"""

import logging
from fastapi import APIRouter, HTTPException

from app.models.map_models import SimulationRequest, SimulationResponse
from app.services.vision import analyze_map_screenshot
from app.services.map_parser import build_unreal_scene
from app.services.unreal_bridge import send_to_unreal

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/simulate", response_model=SimulationResponse)
async def simulate(req: SimulationRequest) -> SimulationResponse:
    """
    Pipeline:
    1. Screenshot → Claude Vision → tespit edilen birimler + arazi
    2. MapData + Vision sonucu → Unreal Engine scene data
    3. Scene data → UE Remote Control API (veya dosyaya yaz)
    """
    if not req.mapData.units:
        raise HTTPException(
            status_code=400,
            detail="Simülasyon için en az 1 birim gereklidir.",
        )

    logger.info(
        "Simülasyon başlatıldı: %d birim, harita=%s",
        len(req.mapData.units),
        req.mapData.mapName,
    )

    # 1. Vision analizi
    try:
        vision_result = await analyze_map_screenshot(req.screenshot, req.mapData)
        logger.info(
            "Vision analizi tamamlandı: %d birim tespit, confidence=%.2f",
            len(vision_result.unitsDetected),
            vision_result.confidence,
        )
    except Exception as e:
        logger.warning("Vision analizi başarısız, map_data kullanılıyor: %s", e)
        from app.services.vision import _fallback_from_map_data
        vision_result = _fallback_from_map_data(req.mapData)

    # 2. UE scene data oluştur
    try:
        scene_data = build_unreal_scene(
            map_data=req.mapData,
            vision_result=vision_result,
            sim_config=req.simulationConfig,
        )
        logger.info("Sahne verisi oluşturuldu: %d UE birimi", len(scene_data.units))
    except Exception as e:
        logger.error("Sahne oluşturma hatası: %s", e)
        raise HTTPException(status_code=500, detail=f"Sahne oluşturma hatası: {e}")

    # 3. Unreal Engine'e gönder
    try:
        response = await send_to_unreal(scene_data)
        response.analysisResult = vision_result
        return response
    except Exception as e:
        logger.error("UE gönderim hatası: %s", e)
        raise HTTPException(status_code=500, detail=f"UE gönderim hatası: {e}")
