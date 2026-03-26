'use client'

import { useMapStore } from '@/store/mapStore'
import type { ToolMode } from '@/types/map'
import { clsx } from 'clsx'

const TOOLS: { mode: ToolMode; label: string; icon: string; tip: string }[] = [
  { mode: 'terrain', label: 'Arazi', icon: '🗺️', tip: 'Arazi boyama' },
  { mode: 'unit', label: 'Birim', icon: '♟️', tip: 'Birim yerleştir' },
  { mode: 'select', label: 'Seç', icon: '🔍', tip: 'Seçim' },
  { mode: 'erase', label: 'Sil', icon: '🧹', tip: 'Sil' },
]

export default function Toolbar() {
  const { toolMode, setToolMode, mapData, setMapName, clearMap } = useMapStore()

  return (
    <div className="flex items-center gap-2 px-3 py-2 bg-army-dark border-b border-army-green/20">
      {/* Map name */}
      <input
        type="text"
        value={mapData.mapName}
        onChange={(e) => setMapName(e.target.value)}
        className="bg-transparent border-b border-army-green/40 text-army-tan font-mono text-sm px-1 w-32 focus:outline-none focus:border-army-tan"
      />

      <div className="w-px h-6 bg-army-green/30" />

      {/* Tool buttons */}
      <div className="flex gap-1">
        {TOOLS.map((t) => (
          <button
            key={t.mode}
            title={t.tip}
            onClick={() => setToolMode(t.mode)}
            className={clsx(
              'flex items-center gap-1 px-2 py-1 rounded text-xs font-mono transition-all',
              toolMode === t.mode
                ? 'bg-army-green text-white'
                : 'text-gray-400 hover:text-white hover:bg-army-green/30'
            )}
          >
            <span>{t.icon}</span>
            <span>{t.label}</span>
          </button>
        ))}
      </div>

      <div className="w-px h-6 bg-army-green/30" />

      {/* Clear */}
      <button
        onClick={() => {
          if (confirm('Haritayı sıfırlamak istediğinize emin misiniz?')) clearMap()
        }}
        className="px-2 py-1 rounded text-xs text-gray-500 hover:text-red-400 hover:bg-red-900/20 transition-all font-mono"
      >
        🗑️ Temizle
      </button>

      {/* Instructions */}
      <div className="ml-auto text-[10px] text-gray-600 font-mono">
        Sol tık: çiz | Sağ tık: iptal | Kaydır: gezin
      </div>
    </div>
  )
}
