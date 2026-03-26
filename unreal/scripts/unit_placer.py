"""
Unreal Engine 5 - Unit Placer
Sahne verisindeki birimleri UE world'e spawn eder.
Birimler için collision, physics ve team tagging ayarlar.

Kullanım: UE Python Console'da çalıştır
"""

import unreal
import json
from pathlib import Path

SCENE_DATA_PATH = Path("/tmp/warsim_ue/scene_data.json")

# Friendly takım rengi (tag)
TEAM_TAGS = {
    "friendly": "Team_Blue",
    "enemy":    "Team_Red",
}

# Materyal override yolları (opsiyonel - takım rengi için)
TEAM_MATERIALS = {
    "friendly": "/Game/Materials/M_Unit_Blue",
    "enemy":    "/Game/Materials/M_Unit_Red",
}


def log(msg: str):
    unreal.log(f"[UnitPlacer] {msg}")


def load_scene_data() -> dict:
    with open(SCENE_DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def setup_unit_actor(actor: unreal.Actor, unit_data: dict):
    """Actor'a takım tag'i, materyal ve component ayarları yapar."""
    side = unit_data["side"]

    # Tags ekle
    team_tag = TEAM_TAGS.get(side, "Team_Neutral")
    actor.tags.append(unreal.Name(team_tag))
    actor.tags.append(unreal.Name(f"Unit_{unit_data['unit_type']}"))

    # Materyal override
    mat_path = TEAM_MATERIALS.get(side)
    if mat_path:
        mat = unreal.EditorAssetLibrary.load_asset(mat_path)
        if mat:
            mesh_comp = actor.get_component_by_class(unreal.StaticMeshComponent)
            if mesh_comp:
                mesh_comp.set_material(0, mat)

    # Skeletal mesh varsa animasyon etkinleştir
    skel_comp = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if skel_comp:
        skel_comp.set_simulation_generates_hit_events(True)


def spawn_unit(unit_data: dict) -> unreal.Actor | None:
    """Tek bir birimi spawn eder ve ayarlar."""
    loc_data = unit_data["location"]
    rot_data = unit_data["rotation"]
    asset_path = unit_data["asset_path"]

    location = unreal.Vector(loc_data["x"], loc_data["y"], loc_data["z"])
    rotation = unreal.Rotator(rot_data["pitch"], rot_data["yaw"], rot_data["roll"])

    # Asset'i yükle
    actor_class = unreal.EditorAssetLibrary.load_asset(asset_path)
    if actor_class is None:
        log(f"Asset bulunamadı: {asset_path} - placeholder kullanılıyor")
        actor_class = unreal.StaticMeshActor  # Fallback

    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(actor_class, location, rotation)
    if actor is None:
        log(f"Spawn başarısız: {unit_data['unit_type']} @ {location}")
        return None

    # Label
    side = unit_data["side"]
    unit_type = unit_data["unit_type"]
    actor.set_actor_label(f"{side.upper()}_{unit_type}")

    # Actor ayarları
    setup_unit_actor(actor, unit_data)

    return actor


def assign_ai_controller(actor: unreal.Actor, ai_ctrl_path: str):
    """Enemy birimine AI Controller atar."""
    ai_class = unreal.EditorAssetLibrary.load_asset(ai_ctrl_path)
    if ai_class is None:
        log(f"AI Controller bulunamadı: {ai_ctrl_path}")
        return

    # Pawn controller
    pawn = actor.cast(unreal.Pawn) if actor else None
    if pawn:
        controller = pawn.get_controller()
        if controller is None:
            # Yeni controller spawn et
            ctrl_loc = actor.get_actor_location()
            ctrl = unreal.EditorLevelLibrary.spawn_actor_from_class(ai_class, ctrl_loc)
            if ctrl:
                pawn.possess(ctrl)
                log(f"AI Controller atandı: {actor.get_actor_label()}")


def place_all_units(scene_data: dict) -> dict:
    """Tüm birimleri yerleştirir. Rapor döndürür."""
    units = scene_data.get("units", [])
    sim_cfg = scene_data.get("simulation_config", {})

    report = {"placed": 0, "failed": 0, "friendly": 0, "enemy": 0}

    with unreal.ScopedEditorTransaction("WarSim: Place Units") as _:
        for unit_data in units:
            actor = spawn_unit(unit_data)
            if actor is None:
                report["failed"] += 1
                continue

            side = unit_data.get("side", "friendly")
            report[side] = report.get(side, 0) + 1
            report["placed"] += 1

            # Düşman birimine AI ata
            ai_ctrl = unit_data.get("ai_controller")
            if ai_ctrl and side == "enemy":
                assign_ai_controller(actor, ai_ctrl)

    return report


def create_team_spawners(scene_data: dict):
    """
    Player Start actor'larını friendly başlangıç noktasına yerleştirir.
    """
    units = scene_data.get("units", [])
    friendly_units = [u for u in units if u.get("side") == "friendly"]

    if not friendly_units:
        return

    # İlk friendly birimin konumuna Player Start yerleştir
    first = friendly_units[0]["location"]
    start_loc = unreal.Vector(first["x"] - 300, first["y"], first["z"] + 50)

    player_start = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PlayerStart, start_loc, unreal.Rotator(0, 0, 0)
    )
    if player_start:
        player_start.set_actor_label("WarSim_PlayerStart")
        log(f"Player Start yerleştirildi: ({start_loc.x:.0f}, {start_loc.y:.0f})")


def main():
    log("Unit Placer başlatıldı")
    try:
        scene_data = load_scene_data()
        report = place_all_units(scene_data)
        create_team_spawners(scene_data)

        log("=" * 40)
        log(f"Yerleştirme tamamlandı:")
        log(f"  ✅ Başarılı : {report['placed']}")
        log(f"  🔵 Dost     : {report['friendly']}")
        log(f"  🔴 Düşman   : {report['enemy']}")
        log(f"  ❌ Başarısız: {report['failed']}")
        log("=" * 40)

    except Exception as e:
        unreal.log_error(f"[UnitPlacer] HATA: {e}")
        raise


if __name__ == "__main__":
    main()
