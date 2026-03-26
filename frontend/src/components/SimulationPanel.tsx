'use client'

import { useRef, useCallback } from 'react'
import { useMapStore } from '@/store/mapStore'
import { clsx } from 'clsx'

interface Props {
  canvasRef: React.RefObject<HTMLCanvasElement>
}

export default function SimulationPanel({ canvasRef }: Props) {
  const {
    simulationConfig,
    updateSimulationConfig,
    isSimulating,
    simulationResult,
    simulationLog,
    simulate,
    resetSimulation,
    mapData,
  } = useMapStore()

  const handleSimulate = useCallback(async () => {
    const canvas = canvasRef.current
    if (!canvas) return

    // Capture canvas as base64 PNG
    const screenshot = canvas.toDataURL('image/png').split(',')[1]
    await simulate(screenshot)
  }, [canvasRef, simulate])

  const friendlyCount = mapData.units.filter((u) => u.side === 'friendly').length
  const enemyCount = mapData.units.filter((u) => u.side === 'enemy').length

  return (
    <div className="space-y-3">
      <div className="text-xs font-bold text-army-tan uppercase tracking-widest mb-2">
        Simülasyon Ayarları
      </div>

      {/* AI Difficulty */}
      <div>
        <label className="text-xs text-gray-400 block mb-1">Düşman AI Zorluğu</label>
        <select
          value={simulationConfig.aiDifficulty}
          onChange={(e) =>
            updateSimulationConfig({ aiDifficulty: e.target.value as typeof simulationConfig.aiDifficulty })
          }
          className="w-full bg-army-dark border border-army-green/30 text-white text-xs rounded px-2 py-1.5 font-mono"
        >
          <option value="easy">Kolay</option>
          <option value="normal">Normal</option>
          <option value="hard">Zor</option>
          <option value="expert">Uzman</option>
        </select>
      </div>

      {/* Weather */}
      <div>
        <label className="text-xs text-gray-400 block mb-1">Hava Durumu</label>
        <select
          value={simulationConfig.weatherCondition}
          onChange={(e) =>
            updateSimulationConfig({ weatherCondition: e.target.value as typeof simulationConfig.weatherCondition })
          }
          className="w-full bg-army-dark border border-army-green/30 text-white text-xs rounded px-2 py-1.5 font-mono"
        >
          <option value="clear">Açık</option>
          <option value="rain">Yağmurlu</option>
          <option value="fog">Sisli</option>
          <option value="snow">Karlı</option>
        </select>
      </div>

      {/* Time of Day */}
      <div>
        <label className="text-xs text-gray-400 block mb-1">Zaman</label>
        <select
          value={simulationConfig.timeOfDay}
          onChange={(e) =>
            updateSimulationConfig({ timeOfDay: e.target.value as typeof simulationConfig.timeOfDay })
          }
          className="w-full bg-army-dark border border-army-green/30 text-white text-xs rounded px-2 py-1.5 font-mono"
        >
          <option value="dawn">Şafak</option>
          <option value="day">Gündüz</option>
          <option value="dusk">Akşam</option>
          <option value="night">Gece</option>
        </select>
      </div>

      {/* Max turns */}
      <div>
        <label className="text-xs text-gray-400 block mb-1">Maks. Tur: {simulationConfig.maxTurns}</label>
        <input
          type="range"
          min={10}
          max={200}
          step={10}
          value={simulationConfig.maxTurns}
          onChange={(e) => updateSimulationConfig({ maxTurns: Number(e.target.value) })}
          className="w-full accent-army-green"
        />
      </div>

      {/* Status */}
      <div className="bg-army-dark/50 rounded p-2 text-xs font-mono space-y-0.5">
        <div className="flex justify-between text-gray-400">
          <span>Dost Birim</span><span className="text-blue-400">{friendlyCount}</span>
        </div>
        <div className="flex justify-between text-gray-400">
          <span>Düşman Birim</span><span className="text-red-400">{enemyCount}</span>
        </div>
        <div className="flex justify-between text-gray-400">
          <span>Toplam</span><span className="text-white">{friendlyCount + enemyCount}</span>
        </div>
      </div>

      {/* Simulate Button */}
      <button
        onClick={handleSimulate}
        disabled={isSimulating || mapData.units.length === 0}
        className={clsx(
          'w-full py-3 rounded font-bold text-sm uppercase tracking-widest transition-all',
          isSimulating
            ? 'bg-yellow-600/50 text-yellow-200 cursor-not-allowed animate-pulse'
            : mapData.units.length === 0
            ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
            : 'bg-gradient-to-b from-red-700 to-red-900 hover:from-red-600 hover:to-red-800 text-white shadow-lg shadow-red-900/50 hover:shadow-red-700/50'
        )}
      >
        {isSimulating ? '⚙️ İşleniyor...' : '🚀 SİMÜLE ET'}
      </button>

      {simulationResult && !isSimulating && (
        <button
          onClick={resetSimulation}
          className="w-full py-1.5 rounded text-xs text-gray-400 hover:text-white border border-gray-700 hover:border-gray-500 transition-all"
        >
          Sıfırla
        </button>
      )}

      {/* Result */}
      {simulationResult && (
        <div
          className={clsx(
            'rounded p-2 text-xs font-mono',
            simulationResult.success ? 'bg-green-900/30 border border-green-700/40 text-green-300' : 'bg-red-900/30 border border-red-700/40 text-red-300'
          )}
        >
          {simulationResult.success ? '✅ ' : '❌ '}
          {simulationResult.message}
          {simulationResult.unrealProjectPath && (
            <div className="mt-1 text-gray-400">
              📁 {simulationResult.unrealProjectPath}
            </div>
          )}
        </div>
      )}

      {/* Log */}
      {simulationLog.length > 0 && (
        <div className="bg-black/60 rounded p-2 max-h-36 overflow-y-auto">
          {simulationLog.map((log, i) => (
            <div key={i} className="text-[10px] font-mono text-green-400/80 leading-4">
              {log}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
