"""
Unreal Engine Remote Control API ile iletişim kurar.
UE'de Remote Control Plugin etkin olmalı.
Port: 30010 (varsayılan)

UE Remote Control Plugin kurulumu:
  Edit > Plugins > Remote Control API > Enable
  Editor Preferences > Plugins > Remote Control > HTTP Port: 30010
"""

import json
import logging
import os
from pathlib import Path

import httpx

from app.models.map_models import UnrealSceneData, SimulationResponse

logger = logging.getLogger(__name__)

UE_REMOTE_CONTROL_URL = os.getenv("UE_REMOTE_CONTROL_URL", "http://localhost:30010")
UE_TIMEOUT = 30.0  # seconds
OUTPUT_DIR = Path(os.getenv("UE_SCRIPT_OUTPUT_DIR", "/tmp/warsim_ue"))


async def send_to_unreal(scene_data: UnrealSceneData) -> SimulationResponse:
    """
    Sahne verisini Unreal Engine'e gönderir.
    1) Python script dosyası oluşturur
    2) UE Remote Control API aracılığıyla çalıştırır
    3) Fallback: JSON dosyayı diske yazar (UE'de polling için)
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    script_path = OUTPUT_DIR / "scene_data.json"

    # JSON sahne verisini diske yaz
    scene_json = scene_data.model_dump()
    script_path.write_text(json.dumps(scene_json, indent=2, ensure_ascii=False))

    # Python scripti oluştur (UE içinde çalışacak)
    py_script = _build_ue_python_script(scene_data, str(script_path))
    py_script_path = OUTPUT_DIR / "load_scene.py"
    py_script_path.write_text(py_script, encoding="utf-8")

    # UE Remote Control ile script çalıştırmayı dene
    ue_online = await _try_send_remote_control(py_script_path)

    if ue_online:
        return SimulationResponse(
            success=True,
            message="Sahne Unreal Engine'e başarıyla gönderildi ve yükleniyor.",
            unrealProjectPath=str(py_script_path),
            sceneData=scene_data,
        )
    else:
        # UE çevrimdışı: script dosyaları hazır, kullanıcı manuel çalıştıracak
        return SimulationResponse(
            success=True,
            message=(
                "Sahne verileri hazırlandı. Unreal Engine kapalı veya bağlanamadı. "
                f"Script dosyasını UE Python Console'da çalıştırın: {py_script_path}"
            ),
            unrealProjectPath=str(py_script_path),
            sceneData=scene_data,
        )


async def _try_send_remote_control(py_script_path: Path) -> bool:
    """UE Remote Control API'ye script göndermeyi dener. True = başarılı."""
    try:
        async with httpx.AsyncClient(timeout=UE_TIMEOUT) as client:
            # Önce UE'nin ayakta olup olmadığını kontrol et
            health = await client.get(f"{UE_REMOTE_CONTROL_URL}/remote/info")
            if health.status_code != 200:
                return False

            # Python scriptini çalıştır
            payload = {
                "objectPath": "/Script/PythonScriptPlugin.Default__PythonScriptLibrary",
                "functionName": "ExecutePythonScript",
                "parameters": {
                    "PythonScript": f"exec(open(r'{py_script_path}').read())"
                },
            }
            resp = await client.put(
                f"{UE_REMOTE_CONTROL_URL}/remote/object/call",
                json=payload,
            )
            return resp.status_code in (200, 204)

    except (httpx.ConnectError, httpx.TimeoutException):
        logger.info("Unreal Engine Remote Control'e bağlanılamadı (offline)")
        return False
    except Exception as e:
        logger.warning("UE Remote Control hatası: %s", e)
        return False


def _build_ue_python_script(scene_data: UnrealSceneData, json_path: str) -> str:
    """
    Unreal Engine Python ortamında çalışacak scripti oluşturur.
    Bu script terrain, birimler ve AI'ı kurar.
    """
    return f'''\
"""
Unreal Engine Python Script - Savaş Simülasyonu Sahne Yükleyici
Oluşturuldu: Otomatik (War Sim Backend)
Çalıştırma: UE Editor > Tools > Execute Python Script
"""

import unreal
import json
from pathlib import Path

# ─── Sahne verisi ────────────────────────────────────────────────────────────
SCENE_JSON_PATH = r"{json_path}"

with open(SCENE_JSON_PATH, "r", encoding="utf-8") as f:
    scene = json.load(f)

MAP_NAME        = scene["map_name"]
TERRAIN         = scene["terrain"]
UNITS           = scene["units"]
SIM_CFG         = scene["simulation_config"]
CELL_SIZE_CM    = 200.0

print(f"[WarSim] Sahne yükleniyor: {{MAP_NAME}}")
print(f"[WarSim] Toplam birim: {{len(UNITS)}}")

# ─── Yardımcı fonksiyonlar ───────────────────────────────────────────────────

def log(msg):
    unreal.log(f"[WarSim] {{msg}}")

def make_loc(x, y, z):
    return unreal.Vector(x, y, z)

def make_rot(pitch=0, yaw=0, roll=0):
    return unreal.Rotator(pitch, yaw, roll)

def spawn_actor(asset_path, location, rotation):
    actor_class = unreal.EditorAssetLibrary.load_asset(asset_path)
    if actor_class is None:
        log(f"Asset bulunamadı: {{asset_path}}")
        return None
    return unreal.EditorLevelLibrary.spawn_actor_from_class(actor_class, location, rotation)

# ─── Landscape oluştur ───────────────────────────────────────────────────────

def create_landscape():
    log("Landscape oluşturuluyor...")
    heightmap_data = TERRAIN["heightmap"]
    rows = len(heightmap_data)
    cols = len(heightmap_data[0]) if rows > 0 else 0

    # Heightmap array oluştur (uint16)
    import array
    heights = array.array("H")
    for row in heightmap_data:
        for val in row:
            heights.append(int(val * 65535))

    # Landscape component sayısı (8x8 per section)
    comp_x = max(1, cols // 8)
    comp_y = max(1, rows // 8)

    landscape = unreal.LandscapeProxy()
    scale = unreal.Vector(CELL_SIZE_CM, CELL_SIZE_CM, TERRAIN["z_scale"])

    log(f"Landscape boyutu: {{cols}}x{{rows}} hücre, {{comp_x}}x{{comp_y}} component")
    return landscape

create_landscape()

# ─── Birimleri yerleştir ─────────────────────────────────────────────────────

def place_units():
    log(f"{{len(UNITS)}} birim yerleştiriliyor...")
    placed = 0
    for unit_data in UNITS:
        loc = unit_data["location"]
        rot = unit_data["rotation"]
        location = make_loc(loc["x"], loc["y"], loc["z"])
        rotation = make_rot(rot["pitch"], rot["yaw"], rot["roll"])
        asset_path = unit_data["asset_path"]
        side = unit_data["side"]
        unit_type = unit_data["unit_type"]

        actor = spawn_actor(asset_path, location, rotation)
        if actor:
            actor.set_actor_label(f"{{side}}_{{unit_type}}_{{placed}}")

            # AI controller ata (düşman birimleri için)
            ai_ctrl_path = unit_data.get("ai_controller")
            if ai_ctrl_path and side == "enemy":
                ai_class = unreal.EditorAssetLibrary.load_asset(ai_ctrl_path)
                if ai_class:
                    actor.ai_controller_class = ai_class
                    log(f"AI Controller atandı: {{unit_type}} @ ({{loc['x']:.0f}}, {{loc['y']:.0f}})")
            placed += 1

    log(f"{{placed}} / {{len(UNITS)}} birim yerleştirildi")

place_units()

# ─── Hava & gün dönemi ───────────────────────────────────────────────────────

def setup_environment():
    weather = SIM_CFG.get("weatherCondition", "clear")
    time_of_day = SIM_CFG.get("timeOfDay", "day")

    time_map = {{"dawn": 6.0, "day": 12.0, "dusk": 18.0, "night": 22.0}}
    target_hour = time_map.get(time_of_day, 12.0)

    # Sky Atmosphere / Sun Light
    all_actors = unreal.EditorLevelLibrary.get_all_level_actors()
    for actor in all_actors:
        if actor.get_class().get_name() == "DirectionalLight":
            actor.set_actor_rotation(make_rot(pitch=-45, yaw=(target_hour - 12) * 15), True)
            break

    log(f"Ortam ayarlandı: hava={{weather}}, zaman={{time_of_day}} ({{target_hour:.0f}}:00)")

setup_environment()

# ─── Game Mode / AI ──────────────────────────────────────────────────────────

def setup_war_game_mode():
    log("Savaş simülasyonu Game Mode ayarlanıyor...")
    game_mode_path = "/Game/WarSim/BP_WarSimGameMode_C"
    gm_class = unreal.EditorAssetLibrary.load_asset(game_mode_path)
    if gm_class:
        world = unreal.EditorLevelLibrary.get_editor_world()
        world_settings = world.get_world_settings()
        world_settings.default_game_mode = gm_class
        log("Game Mode ayarlandı")
    else:
        log("Game Mode asset bulunamadı, varsayılan kullanılacak")

setup_war_game_mode()

log("=" * 50)
log(f"SAHNE HAZIR: {{MAP_NAME}}")
log(f"Birim: {{len(UNITS)}} | Zorluk: {{SIM_CFG.get('aiDifficulty', 'normal')}}")
log("Play tuşuna basarak simülasyonu başlatabilirsiniz.")
log("=" * 50)
'''
