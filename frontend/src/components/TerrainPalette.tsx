'use client'

import { useMapStore } from '@/store/mapStore'
import { TERRAIN_CONFIG } from '@/config/terrain'
import type { TerrainType } from '@/types/map'
import { clsx } from 'clsx'

export default function TerrainPalette() {
  const { selectedTerrain, setSelectedTerrain, toolMode, setToolMode, fillTerrain } = useMapStore()

  return (
    <div className="space-y-2">
      <div className="text-xs font-bold text-army-tan uppercase tracking-widest mb-2">
        Arazi Tipi
      </div>
      <div className="grid grid-cols-2 gap-1">
        {Object.values(TERRAIN_CONFIG).map((t) => (
          <button
            key={t.type}
            onClick={() => {
              setSelectedTerrain(t.type as TerrainType)
              setToolMode('terrain')
            }}
            className={clsx(
              'flex items-center gap-1.5 px-2 py-1.5 rounded text-xs font-mono transition-all',
              selectedTerrain === t.type && toolMode === 'terrain'
                ? 'ring-2 ring-yellow-400 bg-army-dark text-white'
                : 'bg-army-dark/60 text-gray-300 hover:bg-army-dark hover:text-white'
            )}
          >
            <span>{t.emoji}</span>
            <span>{t.label}</span>
          </button>
        ))}
      </div>

      <div className="mt-3">
        <div className="text-xs font-bold text-army-tan uppercase tracking-widest mb-2">
          Hızlı Doldur
        </div>
        <div className="grid grid-cols-2 gap-1">
          {Object.values(TERRAIN_CONFIG).slice(0, 4).map((t) => (
            <button
              key={t.type}
              onClick={() => fillTerrain(t.type as TerrainType)}
              className="text-xs bg-army-brown/40 hover:bg-army-brown/70 text-gray-300 hover:text-white px-2 py-1 rounded transition-all"
            >
              {t.emoji} {t.label} ile doldur
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
