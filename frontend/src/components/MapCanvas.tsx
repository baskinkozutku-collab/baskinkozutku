'use client'

import { useRef, useEffect, useCallback } from 'react'
import { useMapStore } from '@/store/mapStore'
import { TERRAIN_CONFIG, UNIT_CONFIG } from '@/config/terrain'
import type { TerrainType } from '@/types/map'

interface Props {
  canvasRef: React.RefObject<HTMLCanvasElement>
}

export default function MapCanvas({ canvasRef }: Props) {
  const {
    mapData,
    toolMode,
    selectedTerrain,
    hoveredCell,
    setTerrain,
    placeUnit,
    eraseCell,
    setHoveredCell,
  } = useMapStore()

  const isDrawing = useRef(false)

  const getCellFromEvent = useCallback(
    (e: MouseEvent | React.MouseEvent): { x: number; y: number } | null => {
      const canvas = canvasRef.current
      if (!canvas) return null
      const rect = canvas.getBoundingClientRect()
      const scaleX = canvas.width / rect.width
      const scaleY = canvas.height / rect.height
      const px = (e.clientX - rect.left) * scaleX
      const py = (e.clientY - rect.top) * scaleY
      const x = Math.floor(px / mapData.cellSize)
      const y = Math.floor(py / mapData.cellSize)
      if (x < 0 || x >= mapData.width || y < 0 || y >= mapData.height) return null
      return { x, y }
    },
    [canvasRef, mapData.cellSize, mapData.width, mapData.height]
  )

  const applyTool = useCallback(
    (x: number, y: number) => {
      if (toolMode === 'terrain') setTerrain(x, y, selectedTerrain)
      else if (toolMode === 'unit') placeUnit(x, y)
      else if (toolMode === 'erase') eraseCell(x, y)
    },
    [toolMode, selectedTerrain, setTerrain, placeUnit, eraseCell]
  )

  const draw = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const { cells, units, width, height, cellSize } = mapData

    // Draw terrain
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const cell = cells[y][x]
        const config = TERRAIN_CONFIG[cell.terrain]
        ctx.fillStyle = config.color
        ctx.fillRect(x * cellSize, y * cellSize, cellSize, cellSize)

        // Elevation shading
        if (cell.elevation > 0) {
          ctx.fillStyle = `rgba(0,0,0,${cell.elevation * 0.04})`
          ctx.fillRect(x * cellSize, y * cellSize, cellSize, cellSize)
        }
      }
    }

    // Grid lines
    ctx.strokeStyle = 'rgba(0,0,0,0.12)'
    ctx.lineWidth = 0.5
    for (let x = 0; x <= width; x++) {
      ctx.beginPath()
      ctx.moveTo(x * cellSize, 0)
      ctx.lineTo(x * cellSize, height * cellSize)
      ctx.stroke()
    }
    for (let y = 0; y <= height; y++) {
      ctx.beginPath()
      ctx.moveTo(0, y * cellSize)
      ctx.lineTo(width * cellSize, y * cellSize)
      ctx.stroke()
    }

    // Coordinate labels every 4 cells
    ctx.fillStyle = 'rgba(0,0,0,0.3)'
    ctx.font = `${cellSize * 0.28}px monospace`
    ctx.textAlign = 'left'
    ctx.textBaseline = 'top'
    for (let y = 0; y < height; y += 4) {
      for (let x = 0; x < width; x += 4) {
        ctx.fillText(`${x},${y}`, x * cellSize + 2, y * cellSize + 2)
      }
    }

    // Units
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    for (const unit of units) {
      const px = unit.gridX * cellSize
      const py = unit.gridY * cellSize
      const cx = px + cellSize / 2
      const cy = py + cellSize / 2
      const r = cellSize * 0.38

      // NATO-style unit box
      ctx.fillStyle = unit.side === 'friendly' ? '#1a3a8f' : '#8f1a1a'
      ctx.strokeStyle = unit.side === 'friendly' ? '#0a1f5e' : '#5e0a0a'
      ctx.lineWidth = 1.5
      ctx.beginPath()
      ctx.roundRect(px + 2, py + 2, cellSize - 4, cellSize - 4, 3)
      ctx.fill()
      ctx.stroke()

      // Unit icon
      ctx.font = `${cellSize * 0.52}px serif`
      ctx.fillStyle = '#ffffff'
      ctx.fillText(UNIT_CONFIG[unit.type]?.icon ?? '?', cx, cy)
    }

    // Hover highlight
    if (hoveredCell) {
      ctx.strokeStyle = 'rgba(255,255,100,0.9)'
      ctx.lineWidth = 2
      ctx.strokeRect(
        hoveredCell.x * cellSize + 1,
        hoveredCell.y * cellSize + 1,
        cellSize - 2,
        cellSize - 2
      )
    }
  }, [mapData, hoveredCell, canvasRef])

  useEffect(() => {
    draw()
  }, [draw])

  const handleMouseDown = useCallback(
    (e: React.MouseEvent) => {
      isDrawing.current = true
      const cell = getCellFromEvent(e)
      if (cell) applyTool(cell.x, cell.y)
    },
    [getCellFromEvent, applyTool]
  )

  const handleMouseMove = useCallback(
    (e: React.MouseEvent) => {
      const cell = getCellFromEvent(e)
      setHoveredCell(cell)
      if (isDrawing.current && cell) applyTool(cell.x, cell.y)
    },
    [getCellFromEvent, setHoveredCell, applyTool]
  )

  const handleMouseUp = () => {
    isDrawing.current = false
  }

  const handleMouseLeave = () => {
    isDrawing.current = false
    setHoveredCell(null)
  }

  return (
    <canvas
      ref={canvasRef}
      width={mapData.width * mapData.cellSize}
      height={mapData.height * mapData.cellSize}
      className="cursor-crosshair block"
      style={{
        imageRendering: 'pixelated',
        maxWidth: '100%',
        maxHeight: '100%',
      }}
      onMouseDown={handleMouseDown}
      onMouseMove={handleMouseMove}
      onMouseUp={handleMouseUp}
      onMouseLeave={handleMouseLeave}
      onContextMenu={(e) => e.preventDefault()}
    />
  )
}
