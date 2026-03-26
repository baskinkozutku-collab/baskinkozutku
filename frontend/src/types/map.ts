export type TerrainType =
  | 'plains'
  | 'forest'
  | 'mountain'
  | 'water'
  | 'urban'
  | 'desert'
  | 'swamp'
  | 'road'

export type UnitType =
  | 'infantry'
  | 'tank'
  | 'artillery'
  | 'helicopter'
  | 'aircraft'
  | 'anti_air'
  | 'engineer'
  | 'supply'
  | 'recon'
  | 'naval'

export type Side = 'friendly' | 'enemy'

export type ToolMode = 'terrain' | 'unit' | 'select' | 'erase'

export interface MapCell {
  terrain: TerrainType
  elevation: number // 0-10
}

export interface Unit {
  id: string
  type: UnitType
  side: Side
  gridX: number
  gridY: number
  health: number
  count: number
  heading?: number // 0-359 degrees
}

export interface MapData {
  width: number
  height: number
  cellSize: number // pixels per cell
  cells: MapCell[][]
  units: Unit[]
  mapName: string
}

export interface TerrainConfig {
  type: TerrainType
  label: string
  color: string
  movementCost: number
  coverBonus: number
  emoji: string
}

export interface UnitConfig {
  type: UnitType
  label: string
  icon: string
  attackRange: number
  moveRange: number
  attackPower: number
  defense: number
  health: number
  assetPath: string // Unreal Engine asset path
}

export interface SimulationRequest {
  screenshot: string // base64 PNG
  mapData: MapData
  simulationConfig: SimulationConfig
}

export interface SimulationConfig {
  maxTurns: number
  aiDifficulty: 'easy' | 'normal' | 'hard' | 'expert'
  weatherCondition: 'clear' | 'rain' | 'fog' | 'snow'
  timeOfDay: 'dawn' | 'day' | 'dusk' | 'night'
}

export interface SimulationResponse {
  success: boolean
  message: string
  unrealProjectPath?: string
  analysisResult?: VisionAnalysisResult
}

export interface VisionAnalysisResult {
  unitsDetected: DetectedUnit[]
  terrainAnalysis: TerrainSegment[]
  strategicPoints: StrategicPoint[]
  confidence: number
}

export interface DetectedUnit {
  type: UnitType
  side: Side
  x: number
  y: number
  confidence: number
}

export interface TerrainSegment {
  type: TerrainType
  x: number
  y: number
  width: number
  height: number
}

export interface StrategicPoint {
  name: string
  x: number
  y: number
  importance: 'low' | 'medium' | 'high' | 'critical'
}
