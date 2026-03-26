import { create } from 'zustand'
import type {
  MapData,
  MapCell,
  Unit,
  TerrainType,
  UnitType,
  Side,
  ToolMode,
  SimulationConfig,
  SimulationResponse,
} from '@/types/map'
import { GRID_SIZE, CELL_SIZE } from '@/config/terrain'

const createEmptyGrid = (width: number, height: number): MapCell[][] =>
  Array.from({ length: height }, () =>
    Array.from({ length: width }, () => ({ terrain: 'plains' as TerrainType, elevation: 0 }))
  )

interface MapStore {
  mapData: MapData
  selectedTerrain: TerrainType
  selectedUnit: UnitType
  selectedSide: Side
  toolMode: ToolMode
  hoveredCell: { x: number; y: number } | null
  selectedUnitId: string | null
  simulationConfig: SimulationConfig
  isSimulating: boolean
  simulationResult: SimulationResponse | null
  simulationLog: string[]

  setTerrain: (x: number, y: number, terrain: TerrainType) => void
  setElevation: (x: number, y: number, elevation: number) => void
  placeUnit: (x: number, y: number) => void
  removeUnit: (id: string) => void
  eraseCell: (x: number, y: number) => void
  setSelectedTerrain: (terrain: TerrainType) => void
  setSelectedUnit: (unit: UnitType) => void
  setSelectedSide: (side: Side) => void
  setToolMode: (mode: ToolMode) => void
  setHoveredCell: (cell: { x: number; y: number } | null) => void
  setSelectedUnitId: (id: string | null) => void
  updateSimulationConfig: (config: Partial<SimulationConfig>) => void
  setMapName: (name: string) => void
  clearMap: () => void
  fillTerrain: (terrain: TerrainType) => void
  simulate: (screenshot: string) => Promise<void>
  addLog: (message: string) => void
  resetSimulation: () => void
}

export const useMapStore = create<MapStore>((set, get) => ({
  mapData: {
    width: GRID_SIZE,
    height: GRID_SIZE,
    cellSize: CELL_SIZE,
    cells: createEmptyGrid(GRID_SIZE, GRID_SIZE),
    units: [],
    mapName: 'Harita 1',
  },
  selectedTerrain: 'plains',
  selectedUnit: 'infantry',
  selectedSide: 'friendly',
  toolMode: 'terrain',
  hoveredCell: null,
  selectedUnitId: null,
  simulationConfig: {
    maxTurns: 50,
    aiDifficulty: 'normal',
    weatherCondition: 'clear',
    timeOfDay: 'day',
  },
  isSimulating: false,
  simulationResult: null,
  simulationLog: [],

  setTerrain: (x, y, terrain) =>
    set((state) => {
      const cells = state.mapData.cells.map((row) => [...row])
      cells[y][x] = { ...cells[y][x], terrain }
      return { mapData: { ...state.mapData, cells } }
    }),

  setElevation: (x, y, elevation) =>
    set((state) => {
      const cells = state.mapData.cells.map((row) => [...row])
      cells[y][x] = { ...cells[y][x], elevation }
      return { mapData: { ...state.mapData, cells } }
    }),

  placeUnit: (x, y) => {
    const { mapData, selectedUnit, selectedSide } = get()
    const existingUnit = mapData.units.find((u) => u.gridX === x && u.gridY === y)
    if (existingUnit) return

    const newUnit: Unit = {
      id: `${selectedSide}_${selectedUnit}_${Date.now()}`,
      type: selectedUnit,
      side: selectedSide,
      gridX: x,
      gridY: y,
      health: 100,
      count: 1,
      heading: 0,
    }
    set((state) => ({
      mapData: { ...state.mapData, units: [...state.mapData.units, newUnit] },
    }))
  },

  removeUnit: (id) =>
    set((state) => ({
      mapData: {
        ...state.mapData,
        units: state.mapData.units.filter((u) => u.id !== id),
      },
    })),

  eraseCell: (x, y) => {
    set((state) => {
      const cells = state.mapData.cells.map((row) => [...row])
      cells[y][x] = { terrain: 'plains', elevation: 0 }
      const units = state.mapData.units.filter((u) => !(u.gridX === x && u.gridY === y))
      return { mapData: { ...state.mapData, cells, units } }
    })
  },

  setSelectedTerrain: (terrain) => set({ selectedTerrain: terrain }),
  setSelectedUnit: (unit) => set({ selectedUnit: unit }),
  setSelectedSide: (side) => set({ selectedSide: side }),
  setToolMode: (mode) => set({ toolMode: mode }),
  setHoveredCell: (cell) => set({ hoveredCell: cell }),
  setSelectedUnitId: (id) => set({ selectedUnitId: id }),

  updateSimulationConfig: (config) =>
    set((state) => ({
      simulationConfig: { ...state.simulationConfig, ...config },
    })),

  setMapName: (name) =>
    set((state) => ({ mapData: { ...state.mapData, mapName: name } })),

  clearMap: () =>
    set((state) => ({
      mapData: {
        ...state.mapData,
        cells: createEmptyGrid(state.mapData.width, state.mapData.height),
        units: [],
      },
    })),

  fillTerrain: (terrain) =>
    set((state) => ({
      mapData: {
        ...state.mapData,
        cells: state.mapData.cells.map((row) =>
          row.map((cell) => ({ ...cell, terrain }))
        ),
      },
    })),

  addLog: (message) =>
    set((state) => ({
      simulationLog: [
        `[${new Date().toLocaleTimeString('tr-TR')}] ${message}`,
        ...state.simulationLog.slice(0, 99),
      ],
    })),

  resetSimulation: () =>
    set({ isSimulating: false, simulationResult: null, simulationLog: [] }),

  simulate: async (screenshot) => {
    const { mapData, simulationConfig, addLog } = get()
    set({ isSimulating: true, simulationResult: null, simulationLog: [] })

    addLog('Simülasyon başlatılıyor...')
    addLog('Harita ekran görüntüsü yakalandı')
    addLog('Claude Vision API ile harita analiz ediliyor...')

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
      const response = await fetch(`${apiUrl}/api/simulate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          screenshot,
          mapData,
          simulationConfig,
        }),
      })

      if (!response.ok) {
        const err = await response.text()
        throw new Error(err)
      }

      const result: SimulationResponse = await response.json()

      if (result.analysisResult) {
        const ar = result.analysisResult
        addLog(`${ar.unitsDetected.length} birim tespit edildi`)
        addLog(`Arazi analizi tamamlandı (${ar.terrainAnalysis.length} segment)`)
        addLog(`${ar.strategicPoints.length} stratejik nokta bulundu`)
        addLog(`Görüntü güveni: %${Math.round(ar.confidence * 100)}`)
      }

      addLog('Unreal Engine terrain oluşturuluyor...')
      addLog('Birimler koordinatlara yerleştiriliyor...')
      addLog('Düşman AI Behavior Tree yükleniyor...')
      addLog('Savaş simülasyonu başlatıldı!')

      set({ simulationResult: result, isSimulating: false })
    } catch (error) {
      const msg = error instanceof Error ? error.message : 'Bilinmeyen hata'
      addLog(`HATA: ${msg}`)
      set({
        isSimulating: false,
        simulationResult: {
          success: false,
          message: msg,
        },
      })
    }
  },
}))
