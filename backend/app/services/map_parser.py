"""
MapData + VisionAnalysisResult'ı Unreal Engine'e uygun formata dönüştürür.
Grid koordinatlarını UE world-space (cm) koordinatlarına çevirir.
"""

from app.models.map_models import (
    MapData,
    VisionAnalysisResult,
    UnrealSceneData,
    UnrealUnit,
    UnrealTerrainData,
    Vector3D,
    Rotator,
    SimulationConfig,
)

# UE'de her grid hücresinin kaç cm olduğu (200cm = 2 metre)
CELL_SIZE_CM = 200.0

# Unreal Engine asset yolları (projeye göre güncellenmeli)
ASSET_PATHS: dict[str, str] = {
    "infantry":   "/Game/Military/Units/BP_Infantry_C",
    "tank":       "/Game/Military/Units/BP_Tank_C",
    "artillery":  "/Game/Military/Units/BP_Artillery_C",
    "helicopter": "/Game/Military/Units/BP_Helicopter_C",
    "aircraft":   "/Game/Military/Units/BP_Aircraft_C",
    "anti_air":   "/Game/Military/Units/BP_AntiAir_C",
    "engineer":   "/Game/Military/Units/BP_Engineer_C",
    "supply":     "/Game/Military/Units/BP_SupplyTruck_C",
    "recon":      "/Game/Military/Units/BP_Recon_C",
    "naval":      "/Game/Military/Units/BP_Naval_C",
}

# AI controller Blueprint yolları
AI_CONTROLLERS: dict[str, str] = {
    "easy":   "/Game/AI/Controllers/BP_EnemyAI_Easy_C",
    "normal": "/Game/AI/Controllers/BP_EnemyAI_Normal_C",
    "hard":   "/Game/AI/Controllers/BP_EnemyAI_Hard_C",
    "expert": "/Game/AI/Controllers/BP_EnemyAI_Expert_C",
}

# Arazi tipine göre baz yükseklik offset (cm)
TERRAIN_HEIGHT: dict[str, float] = {
    "plains":   0.0,
    "forest":   0.0,
    "mountain": 0.0,  # Heightmap'ten gelecek
    "water":    -50.0,
    "urban":    0.0,
    "desert":   0.0,
    "swamp":    -20.0,
    "road":     5.0,
}


def build_unreal_scene(
    map_data: MapData,
    vision_result: VisionAnalysisResult,
    sim_config: SimulationConfig,
) -> UnrealSceneData:
    """
    MapData'yı ve Vision analizini Unreal Engine scene datasına dönüştürür.
    Vision'dan gelen birimler öncelikli; eksikse map_data units kullanılır.
    """
    terrain = _build_terrain(map_data)
    units = _build_units(map_data, vision_result, sim_config)

    return UnrealSceneData(
        terrain=terrain,
        units=units,
        simulation_config=sim_config,
        map_name=map_data.mapName,
    )


def _build_terrain(map_data: MapData) -> UnrealTerrainData:
    h = map_data.height
    w = map_data.width

    heightmap: list[list[float]] = []
    terrain_types: list[list[str]] = []

    for y in range(h):
        hrow: list[float] = []
        trow: list[str] = []
        for x in range(w):
            cell = map_data.cells[y][x]
            # Normalize elevation (0-10) → (0.0-1.0)
            base_elev = cell.elevation / 10.0
            # Arazi tipine göre ek yükseklik
            if cell.terrain == "mountain":
                base_elev = max(base_elev, 0.4) + 0.1
            elif cell.terrain == "water":
                base_elev = 0.0
            hrow.append(round(min(base_elev, 1.0), 4))
            trow.append(cell.terrain)
        heightmap.append(hrow)
        terrain_types.append(trow)

    return UnrealTerrainData(
        heightmap=heightmap,
        terrain_types=terrain_types,
        width_meters=float(w * CELL_SIZE_CM / 100),
        height_meters=float(h * CELL_SIZE_CM / 100),
        z_scale=600.0,
    )


def _build_units(
    map_data: MapData,
    vision: VisionAnalysisResult,
    sim_config: SimulationConfig,
) -> list[UnrealUnit]:
    """
    Vision API tespit ettiyse onu kullan; değilse doğrudan map_data units.
    """
    ue_units: list[UnrealUnit] = []
    ai_ctrl = AI_CONTROLLERS.get(sim_config.aiDifficulty, AI_CONTROLLERS["normal"])

    # map_data.units kullan (en güvenilir kaynak)
    for unit in map_data.units:
        loc = _grid_to_world(unit.gridX, unit.gridY, map_data)
        terrain_t = map_data.cells[unit.gridY][unit.gridX].terrain
        loc.z += TERRAIN_HEIGHT.get(terrain_t, 0.0)

        asset = ASSET_PATHS.get(unit.type, ASSET_PATHS["infantry"])

        ue_unit = UnrealUnit(
            asset_path=asset,
            location=loc,
            rotation=Rotator(yaw=float(unit.heading)),
            side=unit.side,
            unit_type=unit.type,
            ai_controller=ai_ctrl if unit.side == "enemy" else None,
        )
        ue_units.append(ue_unit)

    # Vision'dan gelen ek birimler (map_data'da olmayan)
    existing_positions = {(u.gridX, u.gridY) for u in map_data.units}
    for vu in vision.unitsDetected:
        if (vu.x, vu.y) not in existing_positions and vu.confidence > 0.7:
            loc = _grid_to_world(vu.x, vu.y, map_data)
            asset = ASSET_PATHS.get(vu.type, ASSET_PATHS["infantry"])
            ue_unit = UnrealUnit(
                asset_path=asset,
                location=loc,
                rotation=Rotator(),
                side=vu.side,
                unit_type=vu.type,
                ai_controller=ai_ctrl if vu.side == "enemy" else None,
            )
            ue_units.append(ue_unit)

    return ue_units


def _grid_to_world(grid_x: int, grid_y: int, map_data: MapData) -> Vector3D:
    """
    Grid koordinatını UE world-space koordinatına çevirir.
    UE X = ileri (kuzey), Y = sağ (doğu), Z = yukarı
    Grid (0,0) → UE (-half_width, -half_height)
    """
    half_w = (map_data.width * CELL_SIZE_CM) / 2.0
    half_h = (map_data.height * CELL_SIZE_CM) / 2.0

    world_x = (grid_x * CELL_SIZE_CM) + (CELL_SIZE_CM / 2) - half_w
    world_y = (grid_y * CELL_SIZE_CM) + (CELL_SIZE_CM / 2) - half_h

    return Vector3D(x=world_x, y=world_y, z=0.0)
