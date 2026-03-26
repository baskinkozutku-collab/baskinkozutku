'use client'

import { useRef, useState } from 'react'
import MapCanvas from '@/components/MapCanvas'
import TerrainPalette from '@/components/TerrainPalette'
import UnitPalette from '@/components/UnitPalette'
import SimulationPanel from '@/components/SimulationPanel'
import Toolbar from '@/components/Toolbar'
import { useMapStore } from '@/store/mapStore'
import { clsx } from 'clsx'

type PanelTab = 'terrain' | 'units' | 'simulate'

export default function Home() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [activeTab, setActiveTab] = useState<PanelTab>('terrain')
  const { hoveredCell, mapData } = useMapStore()

  const hoveredTerrain = hoveredCell
    ? mapData.cells[hoveredCell.y]?.[hoveredCell.x]
    : null
  const hoveredUnit = hoveredCell
    ? mapData.units.find((u) => u.gridX === hoveredCell.x && u.gridY === hoveredCell.y)
    : null

  const TABS: { id: PanelTab; label: string; icon: string }[] = [
    { id: 'terrain', label: 'Arazi', icon: '🗺️' },
    { id: 'units', label: 'Birimler', icon: '♟️' },
    { id: 'simulate', label: 'Simüle Et', icon: '🚀' },
  ]

  return (
    <div className="flex flex-col h-screen bg-[#0f1a0a] text-[#d4c89a]">
      {/* Header */}
      <header className="flex items-center gap-4 px-4 py-2 bg-army-dark border-b border-army-green/30">
        <div className="flex items-center gap-2">
          <span className="text-xl">🎖️</span>
          <span className="font-bold text-army-tan tracking-widest text-sm uppercase">
            Taktik Savaş Simülasyonu
          </span>
        </div>
        <div className="text-xs text-gray-500 font-mono">
          AI Harita Analizi → Unreal Engine
        </div>
        <div className="ml-auto flex gap-4 text-xs font-mono text-gray-500">
          <span>🔵 Dost: {mapData.units.filter((u) => u.side === 'friendly').length}</span>
          <span>🔴 Düşman: {mapData.units.filter((u) => u.side === 'enemy').length}</span>
          <span>📐 {mapData.width}×{mapData.height}</span>
        </div>
      </header>

      {/* Toolbar */}
      <Toolbar />

      {/* Main layout */}
      <div className="flex flex-1 overflow-hidden">
        {/* Canvas area */}
        <div className="flex-1 overflow-auto bg-[#0d1508] flex items-start justify-start p-2 relative">
          <MapCanvas canvasRef={canvasRef} />

          {/* Cell info overlay */}
          {hoveredCell && (
            <div className="absolute bottom-3 left-3 bg-black/80 border border-army-green/30 rounded px-3 py-1.5 text-xs font-mono space-y-0.5 pointer-events-none">
              <div className="text-army-tan">
                📍 X:{hoveredCell.x} Y:{hoveredCell.y}
              </div>
              {hoveredTerrain && (
                <div className="text-gray-400">
                  🗺️ {hoveredTerrain.terrain} | Yükseklik: {hoveredTerrain.elevation}
                </div>
              )}
              {hoveredUnit && (
                <div className={hoveredUnit.side === 'friendly' ? 'text-blue-400' : 'text-red-400'}>
                  ♟️ {hoveredUnit.side === 'friendly' ? 'Dost' : 'Düşman'} {hoveredUnit.type}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Right panel */}
        <div className="w-64 flex flex-col bg-[#15200e] border-l border-army-green/20">
          {/* Tabs */}
          <div className="flex border-b border-army-green/20">
            {TABS.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={clsx(
                  'flex-1 py-2 text-xs font-mono font-bold transition-all',
                  activeTab === tab.id
                    ? 'bg-army-dark text-army-tan border-b-2 border-army-tan'
                    : 'text-gray-500 hover:text-gray-300 hover:bg-army-dark/40'
                )}
              >
                <div>{tab.icon}</div>
                <div>{tab.label}</div>
              </button>
            ))}
          </div>

          {/* Panel content */}
          <div className="flex-1 overflow-y-auto p-3">
            {activeTab === 'terrain' && <TerrainPalette />}
            {activeTab === 'units' && <UnitPalette />}
            {activeTab === 'simulate' && <SimulationPanel canvasRef={canvasRef} />}
          </div>

          {/* Status bar */}
          <div className="px-3 py-2 border-t border-army-green/20 text-[10px] font-mono text-gray-600">
            Pipeline: Harita → Vision API → UE5
          </div>
        </div>
      </div>
    </div>
  )
}
