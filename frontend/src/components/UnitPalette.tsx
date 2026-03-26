'use client'

import { useMapStore } from '@/store/mapStore'
import { UNIT_CONFIG } from '@/config/terrain'
import type { UnitType, Side } from '@/types/map'
import { clsx } from 'clsx'

export default function UnitPalette() {
  const { selectedUnit, selectedSide, setSelectedUnit, setSelectedSide, setToolMode, toolMode, mapData, removeUnit } =
    useMapStore()

  const friendlyCount = mapData.units.filter((u) => u.side === 'friendly').length
  const enemyCount = mapData.units.filter((u) => u.side === 'enemy').length

  return (
    <div className="space-y-3">
      <div className="text-xs font-bold text-army-tan uppercase tracking-widest mb-2">
        Birim Tipi
      </div>

      {/* Side selector */}
      <div className="flex gap-1">
        {(['friendly', 'enemy'] as Side[]).map((side) => (
          <button
            key={side}
            onClick={() => {
              setSelectedSide(side)
              setToolMode('unit')
            }}
            className={clsx(
              'flex-1 py-1.5 rounded text-xs font-bold transition-all',
              side === 'friendly'
                ? selectedSide === 'friendly' && toolMode === 'unit'
                  ? 'bg-blue-700 text-white ring-2 ring-blue-400'
                  : 'bg-blue-900/50 text-blue-300 hover:bg-blue-800/60'
                : selectedSide === 'enemy' && toolMode === 'unit'
                ? 'bg-red-700 text-white ring-2 ring-red-400'
                : 'bg-red-900/50 text-red-300 hover:bg-red-800/60'
            )}
          >
            {side === 'friendly' ? `🔵 Dost (${friendlyCount})` : `🔴 Düşman (${enemyCount})`}
          </button>
        ))}
      </div>

      {/* Unit list */}
      <div className="grid grid-cols-1 gap-1">
        {Object.values(UNIT_CONFIG).map((u) => (
          <button
            key={u.type}
            onClick={() => {
              setSelectedUnit(u.type as UnitType)
              setToolMode('unit')
            }}
            className={clsx(
              'flex items-center gap-2 px-2 py-1.5 rounded text-xs transition-all text-left',
              selectedUnit === u.type && toolMode === 'unit'
                ? 'ring-2 ring-yellow-400 bg-army-dark text-white'
                : 'bg-army-dark/60 text-gray-300 hover:bg-army-dark hover:text-white'
            )}
          >
            <span className="text-sm">{u.icon}</span>
            <div className="flex-1">
              <div className="font-mono">{u.label}</div>
              <div className="text-gray-500 text-[10px]">
                Atk:{u.attackPower} Def:{u.defense} Menzil:{u.attackRange}
              </div>
            </div>
          </button>
        ))}
      </div>

      {/* Placed units summary */}
      {mapData.units.length > 0 && (
        <div className="mt-2">
          <div className="text-xs font-bold text-army-tan uppercase tracking-widest mb-1">
            Yerleştirilen Birimler
          </div>
          <div className="max-h-32 overflow-y-auto space-y-0.5">
            {mapData.units.map((unit) => (
              <div
                key={unit.id}
                className={clsx(
                  'flex items-center justify-between px-2 py-0.5 rounded text-xs',
                  unit.side === 'friendly' ? 'bg-blue-900/30 text-blue-300' : 'bg-red-900/30 text-red-300'
                )}
              >
                <span>
                  {UNIT_CONFIG[unit.type]?.icon} {UNIT_CONFIG[unit.type]?.label} ({unit.gridX},{unit.gridY})
                </span>
                <button
                  onClick={() => removeUnit(unit.id)}
                  className="text-gray-500 hover:text-red-400 ml-2"
                >
                  ✕
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
