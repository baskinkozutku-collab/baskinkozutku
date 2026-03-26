"""
Claude Vision API ile harita ekran görüntüsünü analiz eder.
Birim tipleri, taraflar, arazi ve stratejik noktaları tespit eder.
"""

import json
import logging
from base64 import b64decode

import anthropic

from app.models.map_models import (
    MapData,
    VisionAnalysisResult,
    DetectedUnit,
    TerrainSegment,
    StrategicPoint,
    UnitType,
    Side,
    TerrainType,
)

logger = logging.getLogger(__name__)

ANALYSIS_PROMPT = """\
Bu askeri taktik harita ekran görüntüsünü analiz et.

Harita şu unsurları içeriyor:
- MAVİ/koyu mavi birimler = DOST kuvvetler
- KIRMIZI/koyu kırmızı birimler = DÜŞMAN kuvvetler

Birim ikonları:
⚔️ = piyade (infantry)
🚗 veya tank şekli = tank (tank)
💥 = topçu (artillery)
🚁 = helikopter (helicopter)
✈️ = uçak (aircraft)
🎯 = hava savunma (anti_air)
🔧 = istihkam (engineer)
📦 = ikmal (supply)
👁️ = keşif (recon)
⚓ = deniz (naval)

Arazi renkleri:
- Açık yeşil (#a8c87a) = ova (plains)
- Koyu yeşil (#2d6a2d) = orman (forest)
- Gri-kahve (#8a7a6a) = dağ (mountain)
- Mavi (#4a90c4) = su (water)
- Gri (#9a8a7a) = şehir (urban)
- Sarı-kahve (#d4b87a) = çöl (desert)
- Koyu yeşil-kahve (#5a7a3a) = bataklık (swamp)
- Bej (#c8c0a8) = yol (road)

Lütfen aşağıdaki JSON yapısını döndür (başka hiçbir şey yazma):
{
  "unitsDetected": [
    {"type": "tank", "side": "friendly", "x": 5, "y": 3, "confidence": 0.95}
  ],
  "terrainAnalysis": [
    {"type": "forest", "x": 0, "y": 0, "width": 4, "height": 3}
  ],
  "strategicPoints": [
    {"name": "Tepe 203", "x": 10, "y": 8, "importance": "high"}
  ],
  "confidence": 0.88
}
"""


def _safe_unit_type(val: str) -> UnitType:
    try:
        return UnitType(val)
    except ValueError:
        return UnitType.infantry


def _safe_side(val: str) -> Side:
    try:
        return Side(val)
    except ValueError:
        return Side.friendly


def _safe_terrain(val: str) -> TerrainType:
    try:
        return TerrainType(val)
    except ValueError:
        return TerrainType.plains


async def analyze_map_screenshot(
    screenshot_b64: str, map_data: MapData
) -> VisionAnalysisResult:
    """
    Claude Vision API ile harita görüntüsünü analiz eder.
    map_data, görüntü doğrulaması için referans olarak kullanılır.
    """
    client = anthropic.AsyncAnthropic()

    context = (
        f"Harita boyutu: {map_data.width}x{map_data.height} hücre. "
        f"Kayıtlı birim sayısı: {len(map_data.units)}. "
        f"Harita adı: {map_data.mapName}."
    )

    try:
        message = await client.messages.create(
            model="claude-opus-4-6",
            max_tokens=2048,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": screenshot_b64,
                            },
                        },
                        {
                            "type": "text",
                            "text": f"{ANALYSIS_PROMPT}\n\nEk bağlam: {context}",
                        },
                    ],
                }
            ],
        )

        raw = message.content[0].text.strip()
        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        data = json.loads(raw)
        return _parse_vision_result(data)

    except json.JSONDecodeError as e:
        logger.error("Claude yanıtı JSON parse hatası: %s", e)
        return _fallback_from_map_data(map_data)
    except anthropic.APIError as e:
        logger.error("Claude API hatası: %s", e)
        return _fallback_from_map_data(map_data)


def _parse_vision_result(data: dict) -> VisionAnalysisResult:
    units = [
        DetectedUnit(
            type=_safe_unit_type(u.get("type", "infantry")),
            side=_safe_side(u.get("side", "friendly")),
            x=int(u.get("x", 0)),
            y=int(u.get("y", 0)),
            confidence=float(u.get("confidence", 0.8)),
        )
        for u in data.get("unitsDetected", [])
    ]

    terrain = [
        TerrainSegment(
            type=_safe_terrain(t.get("type", "plains")),
            x=int(t.get("x", 0)),
            y=int(t.get("y", 0)),
            width=int(t.get("width", 1)),
            height=int(t.get("height", 1)),
        )
        for t in data.get("terrainAnalysis", [])
    ]

    strategic = [
        StrategicPoint(
            name=str(s.get("name", "Nokta")),
            x=int(s.get("x", 0)),
            y=int(s.get("y", 0)),
            importance=s.get("importance", "medium"),
        )
        for s in data.get("strategicPoints", [])
    ]

    return VisionAnalysisResult(
        unitsDetected=units,
        terrainAnalysis=terrain,
        strategicPoints=strategic,
        confidence=float(data.get("confidence", 0.75)),
    )


def _fallback_from_map_data(map_data: MapData) -> VisionAnalysisResult:
    """Claude API yanıt vermezse map_data'yı direkt kullan."""
    units = [
        DetectedUnit(
            type=u.type,
            side=u.side,
            x=u.gridX,
            y=u.gridY,
            confidence=1.0,
        )
        for u in map_data.units
    ]
    return VisionAnalysisResult(
        unitsDetected=units,
        terrainAnalysis=[],
        strategicPoints=[],
        confidence=1.0,
    )
