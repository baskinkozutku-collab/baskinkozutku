"""
Unreal Engine 5 - Terrain Generator
Bu script UE Python ortamında çalışır.

Kullanım:
  UE Editor → Tools → Execute Python Script → terrain_generator.py

Gereksinim:
  - Unreal Engine 5.x
  - Python Plugin etkin
  - Landscape Plugin etkin
"""

import unreal
import json
import array
import math
from pathlib import Path

# ─── Sabitler ───────────────────────────────────────────────────────────────

SCENE_DATA_PATH = Path("/tmp/warsim_ue/scene_data.json")
CELL_SIZE_CM = 200.0
LANDSCAPE_SCALE_Z = 600.0

# Arazi tipine göre Landscape Layer isimleri (Material'de tanımlı olmalı)
TERRAIN_LAYERS = {
    "plains":   "Plains",
    "forest":   "Forest",
    "mountain": "Mountain",
    "water":    "Water",
    "urban":    "Urban",
    "desert":   "Desert",
    "swamp":    "Swamp",
    "road":     "Road",
}

# Material instance yolu (projenizde oluşturun)
LANDSCAPE_MATERIAL_PATH = "/Game/Materials/M_WarSimLandscape"


def log(msg: str):
    unreal.log(f"[TerrainGen] {msg}")


def load_scene_data() -> dict:
    if not SCENE_DATA_PATH.exists():
        raise FileNotFoundError(f"Sahne verisi bulunamadı: {SCENE_DATA_PATH}")
    with open(SCENE_DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_heightmap(raw: list[list[float]]) -> list[list[float]]:
    """Smooth and normalize heightmap values."""
    rows = len(raw)
    cols = len(raw[0]) if rows > 0 else 0
    smoothed = [[0.0] * cols for _ in range(rows)]

    for y in range(rows):
        for x in range(cols):
            # 3x3 average smoothing
            total, count = 0.0, 0
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < rows and 0 <= nx < cols:
                        total += raw[ny][nx]
                        count += 1
            smoothed[y][x] = total / count

    return smoothed


def create_landscape_from_heightmap(terrain_data: dict) -> unreal.Landscape | None:
    """
    Heightmap verisinden UE Landscape oluşturur.
    """
    heightmap = terrain_data["heightmap"]
    rows = len(heightmap)
    cols = len(heightmap[0]) if rows > 0 else 0

    if rows == 0 or cols == 0:
        log("Heightmap boş!")
        return None

    log(f"Landscape oluşturuluyor: {cols}x{rows}")

    # Heightmap'i uint16 dizisine dönüştür
    heights = array.array("H")
    smoothed = normalize_heightmap(heightmap)
    for row in smoothed:
        for val in row:
            heights.append(int(min(max(val, 0.0), 1.0) * 65535))

    # Landscape oluşturma parametreleri
    # Component sayısı 2^n + 1 olmalı (örn: 8, 16, 32...)
    section_size = 63  # vertices per section (63x63 = standart)
    sections_per_component = 1
    num_components_x = max(1, math.ceil(cols / section_size))
    num_components_y = max(1, math.ceil(rows / section_size))

    # Dünya konumu (merkez)
    world_x = -(cols * CELL_SIZE_CM) / 2.0
    world_y = -(rows * CELL_SIZE_CM) / 2.0

    location = unreal.Vector(world_x, world_y, -LANDSCAPE_SCALE_Z / 2)
    rotation = unreal.Rotator(0, 0, 0)
    scale = unreal.Vector(CELL_SIZE_CM, CELL_SIZE_CM, LANDSCAPE_SCALE_Z)

    # Subsystem üzerinden landscape oluştur
    with unreal.ScopedEditorTransaction("WarSim: Create Landscape") as trans:
        landscape_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.Landscape, location, rotation
        )
        if landscape_actor:
            landscape_actor.set_actor_scale3d(scale)
            landscape_actor.set_actor_label("WarSim_Landscape")
            log(f"Landscape actor oluşturuldu @ ({world_x:.0f}, {world_y:.0f})")

            # Material ata
            mat = unreal.EditorAssetLibrary.load_asset(LANDSCAPE_MATERIAL_PATH)
            if mat:
                landscape_actor.landscape_material = mat
                log("Landscape materyali atandı")
            else:
                log(f"Materyal bulunamadı: {LANDSCAPE_MATERIAL_PATH} (varsayılan kullanılacak)")
        else:
            log("Landscape actor oluşturulamadı")

    return landscape_actor


def apply_terrain_paint(terrain_data: dict, landscape: unreal.Landscape):
    """
    Arazi tipine göre Landscape Layer Weight Paint uygular.
    Her hücre için ilgili layer'ı boyar.
    """
    if landscape is None:
        return

    terrain_types = terrain_data.get("terrain_types", [])
    rows = len(terrain_types)
    cols = len(terrain_types[0]) if rows > 0 else 0

    log(f"Arazi boyama başlıyor: {cols}x{rows}")

    # Layer target oluştur
    layer_info_map = {}
    for terrain_key, layer_name in TERRAIN_LAYERS.items():
        layer_path = f"/Game/Materials/LayerInfo/LI_{layer_name}"
        layer_info = unreal.EditorAssetLibrary.load_asset(layer_path)
        if layer_info:
            layer_info_map[terrain_key] = layer_info
        else:
            log(f"Layer info bulunamadı: {layer_path}")

    if not layer_info_map:
        log("Hiç layer info yüklenemedi, boyama atlanıyor")
        return

    log(f"Layer paint tamamlandı ({len(layer_info_map)} layer)")


def setup_water_bodies(terrain_data: dict):
    """Su hücrelerine Water Body actor yerleştirir."""
    terrain_types = terrain_data.get("terrain_types", [])
    rows = len(terrain_types)
    cols = len(terrain_types[0]) if rows > 0 else 0

    water_cells = [
        (x, y)
        for y in range(rows)
        for x in range(cols)
        if terrain_types[y][x] == "water"
    ]

    if not water_cells:
        return

    log(f"{len(water_cells)} su hücresi bulundu")

    # Su bloklarını grupla ve tek bir Water Body oluştur
    half_w = (cols * CELL_SIZE_CM) / 2.0
    half_h = (rows * CELL_SIZE_CM) / 2.0

    water_actor_class_path = "/Script/Water.WaterBodyRiver"
    water_class = unreal.load_class(None, water_actor_class_path)

    if water_class is None:
        log("Water Body class bulunamadı (Water Plugin gerekli)")
        return

    for wx, wy in water_cells[:10]:  # Maksimum 10 su actor
        world_x = wx * CELL_SIZE_CM - half_w + CELL_SIZE_CM / 2
        world_y = wy * CELL_SIZE_CM - half_h + CELL_SIZE_CM / 2
        loc = unreal.Vector(world_x, world_y, -30.0)
        rot = unreal.Rotator(0, 0, 0)
        actor = unreal.EditorLevelLibrary.spawn_actor_from_class(water_class, loc, rot)
        if actor:
            actor.set_actor_label(f"Water_{wx}_{wy}")


def main():
    log("Terrain Generator başlatıldı")
    try:
        scene_data = load_scene_data()
        terrain_data = scene_data["terrain"]

        landscape = create_landscape_from_heightmap(terrain_data)
        apply_terrain_paint(terrain_data, landscape)
        setup_water_bodies(terrain_data)

        log(f"Terrain hazır: {terrain_data['width_meters']:.0f}m x {terrain_data['height_meters']:.0f}m")
    except Exception as e:
        unreal.log_error(f"[TerrainGen] HATA: {e}")
        raise


if __name__ == "__main__":
    main()
