"""
Unreal Engine 5 - War Simulation Master Script
Tüm pipeline'ı sırayla çalıştırır:
  1. Terrain oluştur
  2. Birimleri yerleştir
  3. AI controller kur
  4. Simülasyonu başlat

Bu script /tmp/warsim_ue/scene_data.json dosyasını bekler.
Backend tarafından otomatik olarak üretilir ve bu script çalıştırılır.

Kullanım:
  UE Editor → Tools → Execute Python Script → war_simulation.py
  veya
  UE Python Console: exec(open('/tmp/warsim_ue/load_scene.py').read())
"""

import unreal
import json
import time
from pathlib import Path

SCENE_DATA_PATH = Path("/tmp/warsim_ue/scene_data.json")
SCRIPTS_DIR = Path(__file__).parent


def log(msg: str):
    unreal.log(f"[WarSim] {msg}")


def log_header(title: str):
    unreal.log(f"[WarSim] {'='*50}")
    unreal.log(f"[WarSim]  {title}")
    unreal.log(f"[WarSim] {'='*50}")


def load_scene_data() -> dict:
    if not SCENE_DATA_PATH.exists():
        raise FileNotFoundError(
            f"Sahne verisi bulunamadı: {SCENE_DATA_PATH}\n"
            "Backend'den simülasyon başlatın."
        )
    with open(SCENE_DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def run_script(script_path: Path):
    """Alt scripti exec ile çalıştırır."""
    log(f"Script çalıştırılıyor: {script_path.name}")
    with open(script_path, "r", encoding="utf-8") as f:
        code = f.read()
    exec(code, {"__name__": "__main__", "__file__": str(script_path)})


def clear_existing_warsim_actors():
    """Önceki simülasyon actor'larını temizler."""
    labels_to_delete = []
    all_actors = unreal.EditorLevelLibrary.get_all_level_actors()

    for actor in all_actors:
        label = actor.get_actor_label()
        if (
            label.startswith("FRIENDLY_")
            or label.startswith("ENEMY_")
            or label.startswith("WarSim_")
            or label.startswith("Water_")
        ):
            labels_to_delete.append(actor)

    if labels_to_delete:
        log(f"Eski {len(labels_to_delete)} actor temizleniyor...")
        with unreal.ScopedEditorTransaction("WarSim: Clear Old Actors"):
            for actor in labels_to_delete:
                actor.destroy_actor()
        log("Temizlik tamamlandı")
    else:
        log("Temizlenecek eski actor yok")


def configure_world_settings(scene_data: dict):
    """World settings: gravity, game mode, collision."""
    world = unreal.EditorLevelLibrary.get_editor_world()
    ws = world.get_world_settings()

    # Simülasyon config
    sim_cfg = scene_data.get("simulation_config", {})
    weather = sim_cfg.get("weatherCondition", "clear")

    # Yağmur/kar gravity override (physics accuracy)
    if weather in ("rain", "snow"):
        ws.global_gravity_z = -980.0  # normal

    log(f"World Settings ayarlandı (hava: {weather})")


def spawn_visual_effects(scene_data: dict):
    """Hava koşulları için Niagara efektleri."""
    sim_cfg = scene_data.get("simulation_config", {})
    weather = sim_cfg.get("weatherCondition", "clear")

    fx_paths = {
        "rain": "/Game/VFX/NS_Rain",
        "snow": "/Game/VFX/NS_Snow",
        "fog":  "/Game/VFX/NS_Fog",
    }

    fx_path = fx_paths.get(weather)
    if fx_path is None:
        return

    fx_class = unreal.EditorAssetLibrary.load_asset(fx_path)
    if fx_class is None:
        log(f"VFX asset bulunamadı: {fx_path}")
        return

    world = unreal.EditorLevelLibrary.get_editor_world()
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        fx_class,
        unreal.Vector(0, 0, 1000),
        unreal.Rotator(0, 0, 0),
    )
    if actor:
        actor.set_actor_label(f"WarSim_VFX_{weather}")
        log(f"VFX oluşturuldu: {weather}")


def print_final_summary(scene_data: dict):
    units = scene_data.get("units", [])
    friendly = [u for u in units if u.get("side") == "friendly"]
    enemy = [u for u in units if u.get("side") == "enemy"]
    sim_cfg = scene_data.get("simulation_config", {})
    terrain = scene_data.get("terrain", {})

    log_header("SAVAŞ SİMÜLASYONU HAZIR")
    log(f"Harita        : {scene_data.get('map_name', 'Bilinmiyor')}")
    log(f"Boyut         : {terrain.get('width_meters', 0):.0f}m x {terrain.get('height_meters', 0):.0f}m")
    log(f"Dost Birimler : {len(friendly)}")
    log(f"Düşman Birimler: {len(enemy)}")
    log(f"AI Zorluğu    : {sim_cfg.get('aiDifficulty', 'normal').upper()}")
    log(f"Hava Durumu   : {sim_cfg.get('weatherCondition', 'clear')}")
    log(f"Zaman         : {sim_cfg.get('timeOfDay', 'day')}")
    log(f"Maks. Tur     : {sim_cfg.get('maxTurns', 50)}")
    log("")
    log("▶️  Play tuşuna basarak simülasyonu başlatın!")
    log("=" * 50)


def main():
    log_header("SAVAŞ SİMÜLASYONU YÜKLEME BAŞLIYOR")

    try:
        scene_data = load_scene_data()
        log(f"Sahne verisi yüklendi: {scene_data.get('map_name')}")

        # 1. Eski actor'ları temizle
        clear_existing_warsim_actors()

        # 2. World settings
        configure_world_settings(scene_data)

        # 3. Terrain oluştur
        log("ADIM 1/4: Terrain oluşturuluyor...")
        run_script(SCRIPTS_DIR / "terrain_generator.py")

        # 4. Birimleri yerleştir
        log("ADIM 2/4: Birimler yerleştiriliyor...")
        run_script(SCRIPTS_DIR / "unit_placer.py")

        # 5. AI kurulumu
        log("ADIM 3/4: Düşman AI kuruluyor...")
        run_script(SCRIPTS_DIR / "ai_controller.py")

        # 6. Görsel efektler
        log("ADIM 4/4: Görsel efektler ekleniyor...")
        spawn_visual_effects(scene_data)

        # 7. Özet
        print_final_summary(scene_data)

    except FileNotFoundError as e:
        unreal.log_error(f"[WarSim] Dosya bulunamadı: {e}")
    except Exception as e:
        unreal.log_error(f"[WarSim] KRİTİK HATA: {e}")
        import traceback
        unreal.log_error(traceback.format_exc())


if __name__ == "__main__":
    main()
