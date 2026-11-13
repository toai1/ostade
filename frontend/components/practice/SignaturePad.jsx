'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { Eraser, PenLine } from 'lucide-react'

/**
 * Draw-to-sign canvas. Emits a PNG data URL through ``onChange`` after every
 * stroke, and an empty string when cleared. Pointer events cover mouse, touch
 * and pen so the same component works in the desktop app and on a phone.
 */
export default function SignaturePad({ onChange, disabled = false }) {
  const canvasRef = useRef(null)
  const drawing = useRef(false)
  const last = useRef(null)
  const ink = useRef(false)
  const [hasInk, setHasInk] = useState(false)

  const configure = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ratio = Math.max(window.devicePixelRatio || 1, 1)
    const rect = canvas.getBoundingClientRect()
    canvas.width = Math.max(1, Math.floor(rect.width * ratio))
    canvas.height = Math.max(1, Math.floor(rect.height * ratio))
    const ctx = canvas.getContext('2d')
    ctx.scale(ratio, ratio)
    ctx.lineWidth = 2.2
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    ctx.strokeStyle = '#0f172a'
  }, [])

  useEffect(() => {
    configure()
    const observer = new ResizeObserver(() => configure())
    if (canvasRef.current) observer.observe(canvasRef.current)
    window.addEventListener('orientationchange', configure)
    return () => {
      observer.disconnect()
      window.removeEventListener('orientationchange', configure)
    }
  }, [configure])

  const point = (event) => {
    const canvas = canvasRef.current
    const rect = canvas.getBoundingClientRect()
    return { x: event.clientX - rect.left, y: event.clientY - rect.top }
  }

  const start = (event) => {
    if (disabled) return
    event.preventDefault()
    canvasRef.current?.setPointerCapture?.(event.pointerId)
    drawing.current = true
    last.current = point(event)
  }

  const move = (event) => {
    if (!drawing.current || disabled) return
    event.preventDefault()
    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')
    const next = point(event)
    ctx.beginPath()
    ctx.moveTo(last.current.x, last.current.y)
    ctx.lineTo(next.x, next.y)
    ctx.stroke()
    last.current = next
    if (!ink.current) {
      ink.current = true
      setHasInk(true)
    }
  }

  const end = (event) => {
    if (!drawing.current) return
    if (event) event.preventDefault()
    drawing.current = false
    last.current = null
    if (canvasRef.current && ink.current) {
      onChange?.(canvasRef.current.toDataURL('image/png'))
    }
  }

  const clear = () => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    ink.current = false
    setHasInk(false)
    onChange?.('')
  }

  return (
    <div>
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <label className="text-[10px] uppercase tracking-wide text-primary-400">Draw your signature</label>
        <button
          type="button"
          onClick={clear}
          disabled={disabled || !hasInk}
          className="inline-flex items-center gap-1 text-[11px] font-medium text-primary-500 hover:text-red-600 disabled:opacity-40"
        >
          <Eraser className="w-3.5 h-3.5" /> Clear
        </button>
      </div>
      <div className="relative rounded-xl border-2 border-dashed border-primary-200 bg-primary-50/30 overflow-hidden">
        {!hasInk && (
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center gap-1 text-primary-300">
            <PenLine className="w-5 h-5" />
            <span className="text-[11px]">Sign here</span>
          </div>
        )}
        <canvas
          ref={canvasRef}
          className="relative block h-40 w-full touch-none"
          style={{ cursor: disabled ? 'not-allowed' : 'crosshair' }}
          onPointerDown={start}
          onPointerMove={move}
          onPointerUp={end}
          onPointerLeave={end}
          onPointerCancel={end}
        />
      </div>
    </div>
  )
}
