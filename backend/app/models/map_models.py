from pydantic import BaseModel, Field
from typing import Literal, Optional
from enum import Enum


class TerrainType(str, Enum):
    plains = "plains"
    forest = "forest"
    mountain = "mountain"
    water = "water"
    urban = "urban"
    desert = "desert"
    swamp = "swamp"
    road = "road"


class UnitType(str, Enum):
    infantry = "infantry"
    tank = "tank"
    artillery = "artillery"
    helicopter = "helicopter"
    aircraft = "aircraft"
    anti_air = "anti_air"
    engineer = "engineer"
    supply = "supply"
    recon = "recon"
    naval = "naval"


class Side(str, Enum):
    friendly = "friendly"
    enemy = "enemy"


class MapCell(BaseModel):
    terrain: TerrainType = TerrainType.plains
    elevation: int = Field(default=0, ge=0, le=10)


class Unit(BaseModel):
    id: str
    type: UnitType
    side: Side
    gridX: int
    gridY: int
    health: int = 100
    count: int = 1
    heading: int = 0


class MapData(BaseModel):
    width: int
    height: int
    cellSize: int
    cells: list[list[MapCell]]
    units: list[Unit]
    mapName: str


class SimulationConfig(BaseModel):
    maxTurns: int = 50
    aiDifficulty: Literal["easy", "normal", "hard", "expert"] = "normal"
    weatherCondition: Literal["clear", "rain", "fog", "snow"] = "clear"
    timeOfDay: Literal["dawn", "day", "dusk", "night"] = "day"


class SimulationRequest(BaseModel):
    screenshot: str  # base64 PNG
    mapData: MapData
    simulationConfig: SimulationConfig


# ── Vision analysis models ──────────────────────────────────────────────────

class DetectedUnit(BaseModel):
    type: UnitType
    side: Side
    x: int
    y: int
    confidence: float


class TerrainSegment(BaseModel):
    type: TerrainType
    x: int
    y: int
    width: int
    height: int


class StrategicPoint(BaseModel):
    name: str
    x: int
    y: int
    importance: Literal["low", "medium", "high", "critical"]


class VisionAnalysisResult(BaseModel):
    unitsDetected: list[DetectedUnit]
    terrainAnalysis: list[TerrainSegment]
    strategicPoints: list[StrategicPoint]
    confidence: float


# ── Unreal Engine models ────────────────────────────────────────────────────

class Vector3D(BaseModel):
    x: float
    y: float
    z: float


class Rotator(BaseModel):
    pitch: float = 0.0
    yaw: float = 0.0
    roll: float = 0.0


class UnrealUnit(BaseModel):
    asset_path: str
    location: Vector3D
    rotation: Rotator
    scale: Vector3D = Vector3D(x=1.0, y=1.0, z=1.0)
    side: Side
    unit_type: UnitType
    ai_controller: Optional[str] = None


class UnrealTerrainData(BaseModel):
    heightmap: list[list[float]]  # normalized 0-1
    terrain_types: list[list[str]]
    width_meters: float
    height_meters: float
    z_scale: float = 500.0


class UnrealSceneData(BaseModel):
    terrain: UnrealTerrainData
    units: list[UnrealUnit]
    simulation_config: SimulationConfig
    map_name: str


# ── Response models ─────────────────────────────────────────────────────────

class SimulationResponse(BaseModel):
    success: bool
    message: str
    unrealProjectPath: Optional[str] = None
    analysisResult: Optional[VisionAnalysisResult] = None
    sceneData: Optional[UnrealSceneData] = None
