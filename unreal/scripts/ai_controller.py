"""
Unreal Engine 5 - Enemy AI Controller & Behavior Tree Setup
Bu dosya UE C++ ile implement edilmesi gereken AI sisteminin
Blueprint/Python kurulum scriptini içerir.

AI Mimarisi:
  EnemyAIController (C++)
    └─ Behavior Tree (BT_EnemyAI_<Difficulty>)
         ├─ Blackboard (BB_EnemyUnit)
         ├─ Service: BTService_UpdatePerception
         ├─ Service: BTService_ChooseTactic
         └─ Selector (Root)
              ├─ Sequence: Attack
              │    ├─ BTTask_FindTarget
              │    ├─ BTTask_MoveToAttackPosition
              │    └─ BTTask_FireWeapon
              ├─ Sequence: Flank
              │    ├─ BTTask_CalculateFlankRoute
              │    └─ BTTask_ExecuteFlank
              ├─ Sequence: Advance
              │    ├─ BTTask_FindObjective
              │    └─ BTTask_MoveToObjective
              └─ Task: Defend (Hold Position)

Zorluk seviyeleri:
  Easy   - Direkt saldırı, kör hareket
  Normal - Temel taktikler, basit flank
  Hard   - Koordineli saldırı, geri çekilme
  Expert - MCTS tabanlı taktik planlama, baskı + flank kombini
"""

import unreal
import json
from pathlib import Path

SCENE_DATA_PATH = Path("/tmp/warsim_ue/scene_data.json")

# Behavior Tree asset yolları
BT_PATHS = {
    "easy":   "/Game/AI/BehaviorTrees/BT_EnemyAI_Easy",
    "normal": "/Game/AI/BehaviorTrees/BT_EnemyAI_Normal",
    "hard":   "/Game/AI/BehaviorTrees/BT_EnemyAI_Hard",
    "expert": "/Game/AI/BehaviorTrees/BT_EnemyAI_Expert",
}

BLACKBOARD_PATH = "/Game/AI/Blackboards/BB_EnemyUnit"

# AI Perception config
PERCEPTION_CONFIG = {
    "sight_radius":    2000.0,   # cm
    "lose_sight":      2500.0,   # cm
    "peripheral_angle": 90.0,   # derece
    "hearing_range":   1500.0,  # cm
}


def log(msg: str):
    unreal.log(f"[AIController] {msg}")


def load_scene_data() -> dict:
    with open(SCENE_DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def setup_ai_perception(controller: unreal.AIController, difficulty: str):
    """AI Perception bileşenlerini ayarlar."""
    # Sight config
    sight_config = unreal.AISenseConfig_Sight()
    mult = {"easy": 0.7, "normal": 1.0, "hard": 1.3, "expert": 1.6}.get(difficulty, 1.0)

    sight_config.sight_radius         = PERCEPTION_CONFIG["sight_radius"] * mult
    sight_config.lose_sight_radius    = PERCEPTION_CONFIG["lose_sight"] * mult
    sight_config.peripheral_vision_angle_degrees = PERCEPTION_CONFIG["peripheral_angle"]
    sight_config.detection_by_affiliation.detect_neutrals  = False
    sight_config.detection_by_affiliation.detect_friendlies = False
    sight_config.detection_by_affiliation.detect_enemies    = True

    # Hearing config
    hearing_config = unreal.AISenseConfig_Hearing()
    hearing_config.hearing_range = PERCEPTION_CONFIG["hearing_range"] * mult

    # AIPerception component
    perception_comp = controller.get_component_by_class(unreal.AIPerceptionComponent)
    if perception_comp:
        perception_comp.configure_sense(sight_config)
        perception_comp.configure_sense(hearing_config)
        perception_comp.set_dominant_sense(unreal.AISense_Sight)
        log(f"Perception ayarlandı: sight={sight_config.sight_radius:.0f}cm")


def setup_behavior_tree(controller: unreal.AIController, difficulty: str) -> bool:
    """Behavior Tree'yi yükler ve çalıştırır."""
    bt_path = BT_PATHS.get(difficulty, BT_PATHS["normal"])
    bt_asset = unreal.EditorAssetLibrary.load_asset(bt_path)

    if bt_asset is None:
        log(f"BT bulunamadı: {bt_path}")
        return False

    bb_asset = unreal.EditorAssetLibrary.load_asset(BLACKBOARD_PATH)
    if bb_asset:
        controller.use_blackboard(bb_asset, unreal.BlackboardComponent())

    controller.run_behavior_tree(bt_asset)
    log(f"Behavior Tree çalıştırıldı: {difficulty}")
    return True


def setup_ai_for_all_enemies(scene_data: dict):
    """Tüm düşman birimlerine AI ayarlar."""
    difficulty = scene_data.get("simulation_config", {}).get("aiDifficulty", "normal")
    log(f"Düşman AI kurulumu: zorluk={difficulty}")

    world = unreal.EditorLevelLibrary.get_editor_world()
    all_actors = unreal.EditorLevelLibrary.get_all_level_actors()

    enemy_actors = [
        a for a in all_actors
        if unreal.Name("Team_Red") in a.tags
    ]

    log(f"{len(enemy_actors)} düşman birim bulundu")

    success_count = 0
    for actor in enemy_actors:
        pawn = actor.cast(unreal.Pawn)
        if pawn is None:
            continue

        controller = pawn.get_controller()
        if controller is None:
            continue

        ai_ctrl = controller.cast(unreal.AIController)
        if ai_ctrl is None:
            continue

        setup_ai_perception(ai_ctrl, difficulty)
        if setup_behavior_tree(ai_ctrl, difficulty):
            success_count += 1

    log(f"AI kurulumu tamamlandı: {success_count}/{len(enemy_actors)} birim")
    return success_count


def create_war_sim_game_state():
    """
    WarSimGameState actor'ı oluşturur - simülasyon yönetimi için.
    Bu actor turn sayısını, skorları ve oyun durumunu takip eder.
    """
    game_state_path = "/Game/WarSim/BP_WarSimGameState_C"
    gs_class = unreal.EditorAssetLibrary.load_asset(game_state_path)

    if gs_class is None:
        log("WarSimGameState bulunamadı, oluşturuluyor...")
        return None

    # Dünya merkezine yerleştir
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        gs_class, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)
    )
    if actor:
        actor.set_actor_label("WarSim_GameState")
        log("WarSimGameState oluşturuldu")
    return actor


def setup_difficulty_parameters(difficulty: str) -> dict:
    """
    Zorluk seviyesine göre AI parametrelerini döndürür.
    Bu değerler Blueprint'teki Data Table'a aktarılabilir.
    """
    params = {
        "easy": {
            "reaction_time": 2.0,       # saniye
            "accuracy": 0.4,            # 0-1
            "flanking_probability": 0.1,
            "retreat_threshold": 0.2,   # HP oranı
            "coordination_radius": 500.0,
        },
        "normal": {
            "reaction_time": 1.0,
            "accuracy": 0.65,
            "flanking_probability": 0.35,
            "retreat_threshold": 0.35,
            "coordination_radius": 1000.0,
        },
        "hard": {
            "reaction_time": 0.5,
            "accuracy": 0.8,
            "flanking_probability": 0.6,
            "retreat_threshold": 0.5,
            "coordination_radius": 2000.0,
        },
        "expert": {
            "reaction_time": 0.2,
            "accuracy": 0.95,
            "flanking_probability": 0.85,
            "retreat_threshold": 0.65,
            "coordination_radius": 5000.0,
        },
    }
    return params.get(difficulty, params["normal"])


def main():
    log("AI Controller Setup başlatıldı")
    try:
        scene_data = load_scene_data()
        difficulty = scene_data.get("simulation_config", {}).get("aiDifficulty", "normal")

        params = setup_difficulty_parameters(difficulty)
        log(f"AI Parametreleri ({difficulty}):")
        for k, v in params.items():
            log(f"  {k}: {v}")

        count = setup_ai_for_all_enemies(scene_data)
        create_war_sim_game_state()

        log("=" * 40)
        log(f"AI Kurulumu Tamamlandı")
        log(f"  Zorluk  : {difficulty}")
        log(f"  AI Birim: {count}")
        log("=" * 40)

    except Exception as e:
        unreal.log_error(f"[AIController] HATA: {e}")
        raise


if __name__ == "__main__":
    main()
