'use client'

import { useState, useRef, useEffect, useCallback } from 'react'
import {
  Pencil, Eraser, Type, Image as ImageIcon, Pen, Crop, Sparkles,
  Undo2, Download, Upload, ChevronLeft, ChevronRight,
  Minus, Plus, Palette
} from 'lucide-react'

const TOOLS = [
  { id: 'pencil', icon: Pencil, label: 'Pencil' },
  { id: 'eraser', icon: Eraser, label: 'Eraser' },
  { id: 'text', icon: Type, label: 'Text' },
  { id: 'image', icon: ImageIcon, label: 'Image' },
  { id: 'signature', icon: Pen, label: 'Sign' },
  { id: 'enhance', icon: Sparkles, label: 'Enhance' },
]

const PRESET_COLORS = ['#000000', '#FFFFFF', '#FF0000', '#0000FF', '#00AA00', '#FFA500', '#800080', '#FF69B4', '#00BCD4', '#607D8B']

function SignaturePad({ onConfirm, onCancel }) {
  const canvasRef = useRef(null)
  const drawing = useRef(false)
  const strokes = useRef([])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const getPt = (e) => {
      const rect = canvas.getBoundingClientRect()
      return { x: e.clientX - rect.left, y: e.clientY - rect.top }
    }

    const redraw = () => {
      const ctx = canvas.getContext('2d')
      const rect = canvas.getBoundingClientRect()
      canvas.width = rect.width * window.devicePixelRatio
      canvas.height = rect.height * window.devicePixelRatio
      ctx.scale(window.devicePixelRatio, window.devicePixelRatio)
      ctx.clearRect(0, 0, rect.width, rect.height)
      for (const stroke of strokes.current) {
        if (stroke.length < 2) continue
        ctx.beginPath()
        ctx.strokeStyle = '#000000'
        ctx.lineWidth = 3
        ctx.lineCap = 'round'
        ctx.lineJoin = 'round'
        ctx.moveTo(stroke[0].x, stroke[0].y)
        for (let i = 1; i < stroke.length; i++) ctx.lineTo(stroke[i].x, stroke[i].y)
        ctx.stroke()
      }
    }

    const onDown = (e) => {
      drawing.current = true
      strokes.current = [[getPt(e)]]
    }
    const onMove = (e) => {
      if (!drawing.current) return
      strokes.current[strokes.current.length - 1].push(getPt(e))
      redraw()
    }
    const onUp = () => { drawing.current = false }

    canvas.addEventListener('mousedown', onDown)
    canvas.addEventListener('mousemove', onMove)
    canvas.addEventListener('mouseup', onUp)
    canvas.addEventListener('mouseleave', onUp)
    return () => {
      canvas.removeEventListener('mousedown', onDown)
      canvas.removeEventListener('mousemove', onMove)
      canvas.removeEventListener('mouseup', onUp)
      canvas.removeEventListener('mouseleave', onUp)
    }
  }, [])

  const handleConfirm = () => {
    const canvas = canvasRef.current
    if (!canvas) return
    onConfirm(canvas.toDataURL())
  }

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center">
      <div className="bg-white rounded-xl p-6 shadow-xl">
        <h3 className="font-semibold text-lg mb-4">Draw your signature</h3>
        <div className="border-2 border-gray-300 rounded-lg mb-4">
          <canvas ref={canvasRef} className="w-[400px] h-[200px]" />
        </div>
        <div className="flex gap-3 justify-end">
          <button onClick={onCancel} className="btn-secondary">Cancel</button>
          <button onClick={handleConfirm} className="btn-primary">Use Signature</button>
            </div>

          </div>
    </div>
  )
}

export default function PDFEditor() {
  const [file, setFile] = useState(null)
  const [currentPage, setCurrentPage] = useState(0)
  const [pageCount, setPageCount] = useState(0)
  const [activeTool, setActiveTool] = useState('pencil')
  const [color, setColor] = useState('#000000')
  const [strokeWidth, setStrokeWidth] = useState(3)
  const [fontSize, setFontSize] = useState(24)
  const [pageWidth, setPageWidth] = useState(595)
  const [pageHeight, setPageHeight] = useState(842)
  const [processing, setProcessing] = useState(false)
  const [result, setResult] = useState(null)
  const [showColorPicker, setShowColorPicker] = useState(false)
  const [showSignatureModal, setShowSignatureModal] = useState(false)
  const [renderError, setRenderError] = useState(null)
  const [loadingPdf, setLoadingPdf] = useState(false)
  const [strokes, setStrokes] = useState([])
  const [annotations, setAnnotations] = useState([])
  const [currentPageImg, setCurrentPageImg] = useState(null)
  const [displayWidth, setDisplayWidth] = useState(0)
  const [displayHeight, setDisplayHeight] = useState(0)
  const [draggingAnn, setDraggingAnn] = useState(null)
  const [enhancedPreview, setEnhancedPreview] = useState(null)
  const [selectedAnn, setSelectedAnn] = useState(null)
  const [debugMsg, setDebugMsg] = useState('')

  const containerRef = useRef(null)
  const drawCanvasRef = useRef(null)
  const drawingRef = useRef(false)
  const currentStrokeRef = useRef([])
  const loadingPageRef = useRef(-1)
  const strokeIdCounter = useRef(0)
  const dragOffset = useRef({ x: 0, y: 0 })

  const getCanvasPoint = useCallback((e) => {
    const canvas = drawCanvasRef.current
    if (!canvas) return { x: 0, y: 0 }
    const rect = canvas.getBoundingClientRect()
    const scaleX = displayWidth > 0 ? pageWidth / displayWidth : 1
    const scaleY = displayHeight > 0 ? pageHeight / displayHeight : 1
    return {
      x: (e.clientX - rect.left) * scaleX,
      y: (e.clientY - rect.top) * scaleY,
    }
  }, [displayWidth, displayHeight, pageWidth, pageHeight])

  const redrawCanvas = useCallback(() => {
    const canvas = drawCanvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    const dpr = window.devicePixelRatio || 1
    canvas.width = displayWidth * dpr
    canvas.height = displayHeight * dpr
    ctx.scale(dpr, dpr)
    ctx.clearRect(0, 0, displayWidth, displayHeight)
    for (const stroke of strokes) {
      if (stroke.page !== currentPage) continue
      if (stroke.points.length < 2) continue
      ctx.beginPath()
      ctx.strokeStyle = stroke.color
      ctx.lineWidth = stroke.width
      ctx.lineCap = 'round'
      ctx.lineJoin = 'round'
      ctx.moveTo(stroke.points[0].x, stroke.points[0].y)
      for (let i = 1; i < stroke.points.length; i++) ctx.lineTo(stroke.points[i].x, stroke.points[i].y)
      ctx.stroke()
    }
  }, [strokes, currentPage, displayWidth, displayHeight])

  const fetchPageFromBackend = useCallback(async (f, pageIdx) => {
    const fd = new FormData()
    fd.append('file', f)
    const res = await fetch(`/api/pdf-editor/page-image?page=${pageIdx}&dpi=200`, { method: 'POST', body: fd })
    if (!res.ok) {
      let msg = `Backend error (${res.status})`
      try { const errData = await res.json(); if (errData.error) msg += ': ' + errData.error } catch {}
      throw new Error(msg)
    }
    return await res.json()
  }, [])

  useEffect(() => {
    if (!file) return
    setResult(null)
    setPageCount(0)
    setCurrentPage(0)
    setStrokes([])
    setAnnotations([])
    setCurrentPageImg(null)
    setEnhancedPreview(null)
    drawingRef.current = false
    currentStrokeRef.current = []
    strokeIdCounter.current = 0
    const loadPdf = async () => {
      setLoadingPdf(true)
      setRenderError(null)
      try {
        const data = await fetchPageFromBackend(file, 0)
        setPageCount(data.page_count)
        setPageWidth(data.width)
        setPageHeight(data.height)
      } catch (err) {
        setRenderError(`Failed to load PDF: ${err.message}`)
      } finally {
        setLoadingPdf(false)
      }
    }
    loadPdf()
  }, [file, fetchPageFromBackend])

  useEffect(() => {
    if (!file || pageCount === 0) return
    const loadPage = async () => {
      setRenderError(null)
      loadingPageRef.current = currentPage
      const thisPage = currentPage
      try {
        const data = await fetchPageFromBackend(file, currentPage)
        if (loadingPageRef.current !== thisPage) return
        setCurrentPageImg(`data:image/png;base64,${data.image}`)
        setDisplayWidth(data.width)
        setDisplayHeight(data.height)
        setEnhancedPreview(null)
      } catch (err) {
        setRenderError(`Failed to render page: ${err.message}`)
      }
    }
    loadPage()
  }, [currentPage, file, pageCount, fetchPageFromBackend])

  useEffect(() => { redrawCanvas() }, [strokes, currentPage, displayWidth, displayHeight, redrawCanvas])

  const switchTool = (toolId) => {
    setActiveTool(toolId)
    setShowColorPicker(false)
    if (toolId === 'signature') {
      setShowSignatureModal(true)
    } else if (toolId === 'enhance') {
      handleEnhance()
      setActiveTool('pencil')
    } else if (toolId === 'text') {
      const id = Date.now()
      setAnnotations(prev => [...prev, {
        id, type: 'text', page: currentPage,
        x: displayWidth / 2 - 60, y: displayHeight / 2,
        text: '', fontSize, color,
      }])
      setSelectedAnn(id)
    }
  }

  const handleSignatureConfirm = (dataUrl) => {
    setAnnotations(prev => [...prev, {
      id: Date.now(),
      type: 'image',
      page: currentPage,
      x: 50,
      y: 50,
      width: 200,
      height: 100,
      src: dataUrl,
    }])
    setShowSignatureModal(false)
  }

  const handleMouseDown = (e) => {
    setDebugMsg(`click: tool=${activeTool} btn=${e.button} target=${e.target.tagName}`)
    setTimeout(() => setDebugMsg(''), 3000)
    if (e.button !== 0) return
    setSelectedAnn(null)
    if (activeTool === 'pencil') {
      drawingRef.current = true
      currentStrokeRef.current = [getCanvasPoint(e)]
    } else if (activeTool === 'eraser') {
      const pt = getCanvasPoint(e)
      const size = strokeWidth * 5
      const toRemove = []
      for (let i = 0; i < strokes.length; i++) {
        const s = strokes[i]
        if (s.page !== currentPage) continue
        for (const p of s.points) {
          if (Math.abs(p.x - pt.x) < size / 2 && Math.abs(p.y - pt.y) < size / 2) {
            toRemove.push(i)
            break
          }
        }
      }
      if (toRemove.length > 0) setStrokes(prev => prev.filter((_, i) => !toRemove.includes(i)))
    } else if (activeTool === 'image') {
      const pt = getCanvasPoint(e)
      const input = document.createElement('input')
      input.type = 'file'
      input.accept = 'image/*'
      input.onchange = (ev) => {
        const f = ev.target.files[0]
        if (!f) return
        const reader = new FileReader()
        reader.onload = (ee) => {
          const maxW = containerRef.current ? containerRef.current.offsetWidth * 0.5 : 400
          const img = new Image()
          img.onload = () => {
            const scale = Math.min(1, maxW / img.width)
            const id = Date.now()
            setAnnotations(prev => [...prev, {
              id, type: 'image', page: currentPage,
              x: pt.x, y: pt.y,
              width: img.width * scale, height: img.height * scale,
              src: ee.target.result,
            }])
            setSelectedAnn(id)
          }
          img.src = ee.target.result
        }
        reader.readAsDataURL(f)
      }
      input.click()
    } else if (activeTool === 'text') {
      const pt = getCanvasPoint(e)
      const id = Date.now()
      setAnnotations(prev => [...prev, {
        id, type: 'text', page: currentPage,
        x: pt.x, y: pt.y,
        text: '', fontSize, color,
      }])
      setSelectedAnn(id)
    }
  }

  const handleMouseMove = (e) => {
    if (activeTool === 'pencil' && drawingRef.current) {
      const pt = getCanvasPoint(e)
      currentStrokeRef.current.push(pt)
      const canvas = drawCanvasRef.current
      if (!canvas) return
      const ctx = canvas.getContext('2d')
      if (!ctx) return
      const dpr = window.devicePixelRatio || 1
      canvas.width = displayWidth * dpr
      canvas.height = displayHeight * dpr
      ctx.scale(dpr, dpr)
      ctx.clearRect(0, 0, displayWidth, displayHeight)
      for (const stroke of strokes) {
        if (stroke.page !== currentPage) continue
        if (stroke.points.length < 2) continue
        ctx.beginPath()
        ctx.strokeStyle = stroke.color
        ctx.lineWidth = stroke.width
        ctx.lineCap = 'round'
        ctx.lineJoin = 'round'
        ctx.moveTo(stroke.points[0].x, stroke.points[0].y)
        for (let i = 1; i < stroke.points.length; i++) ctx.lineTo(stroke.points[i].x, stroke.points[i].y)
        ctx.stroke()
      }
      const pts = currentStrokeRef.current
      if (pts.length >= 2) {
        ctx.beginPath()
        ctx.strokeStyle = color
        ctx.lineWidth = strokeWidth
        ctx.lineCap = 'round'
        ctx.lineJoin = 'round'
        ctx.moveTo(pts[0].x, pts[0].y)
        for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y)
        ctx.stroke()
      }
    }
  }

  const handleMouseUp = () => {
    if (activeTool === 'pencil' && drawingRef.current && currentStrokeRef.current.length >= 2) {
      setStrokes(prev => [...prev, {
        id: strokeIdCounter.current++,
        page: currentPage,
        color,
        width: strokeWidth,
        points: [...currentStrokeRef.current],
      }])
    }
    drawingRef.current = false
    currentStrokeRef.current = []
  }

  const handleUndo = () => {
    if (strokes.length > 0) {
      setStrokes(prev => prev.slice(0, -1))
    } else if (annotations.length > 0) {
      setAnnotations(prev => prev.slice(0, -1))
    }
  }

  const handleEnhance = async () => {
    if (!file) return
    setProcessing(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('page', String(currentPage))
      const res = await fetch('/api/pdf-editor/preview-enhance', { method: 'POST', body: fd })
      if (!res.ok) throw new Error('Enhance failed')
      const data = await res.json()
      setEnhancedPreview(`data:image/png;base64,${data.image}`)
    } catch (err) {
      setRenderError(`Enhance failed: ${err.message}`)
    } finally {
      setProcessing(false)
    }
  }

  const goToPage = (delta) => {
    const newPage = currentPage + delta
    if (newPage >= 0 && newPage < pageCount) setCurrentPage(newPage)
    setSelectedAnn(null)
  }

  const handleFileSelect = (e) => {
    const f = e.target.files[0]
    if (!f || f.type !== 'application/pdf') {
      if (f) alert('Please select a PDF file')
      return
    }
    resetEditor()
    setFile(f)
  }

  const resetEditor = () => {
    setCurrentPage(0)
    setResult(null)
    setRenderError(null)
    setStrokes([])
    setAnnotations([])
    setCurrentPageImg(null)
    setEnhancedPreview(null)
    setPageCount(0)
    setSelectedAnn(null)
    drawingRef.current = false
    currentStrokeRef.current = []
    strokeIdCounter.current = 0
  }

  const hexToRgb = (hex) => {
    const r = parseInt(hex.slice(1, 3), 16) / 255
    const g = parseInt(hex.slice(3, 5), 16) / 255
    const b = parseInt(hex.slice(5, 7), 16) / 255
    return [r, g, b]
  }

  const handleApply = async () => {
    if (!file) return
    setProcessing(true)
    setResult(null)
    try {
      const operations = []
      for (const stroke of strokes) {
        if (stroke.page !== currentPage) continue
        if (stroke.points.length < 2) continue
        operations.push({
          type: 'add-drawing',
          page: currentPage,
          strokes: stroke.points.map(p => ({ x: p.x, y: p.y })),
          color: hexToRgb(stroke.color),
          width: stroke.width,
        })
      }
      for (const ann of annotations) {
        if (ann.page !== currentPage) continue
        if (ann.type === 'text') {
          operations.push({
            type: 'add-text', page: currentPage, x: ann.x, y: ann.y,
            text: ann.text, font_size: ann.fontSize, color: hexToRgb(ann.color),
          })
        } else if (ann.type === 'image') {
          operations.push({
            type: 'add-image', page: currentPage, x: ann.x, y: ann.y,
            width: ann.width, height: ann.height, image_data: ann.src.split(',')[1],
          })
        }
      }
      if (pageWidth !== 595 || pageHeight !== 842) {
        operations.push({ type: 'resize-page', page: currentPage, width: pageWidth, height: pageHeight })
      }
      operations.push({ type: 'enhance' })
      if (operations.length <= 1) {
        setResult({ success: false, error: 'No edits to apply' })
        setProcessing(false)
        return
      }
      const fd = new FormData()
      fd.append('file', file)
      fd.append('operations', JSON.stringify(operations))
      const res = await fetch('/api/pdf-editor/apply', { method: 'POST', body: fd })
      if (!res.ok) {
        const errText = await res.text().catch(() => 'Unknown error')
        throw new Error(`Server error (${res.status}): ${errText}`)
      }
      const blob = await res.blob()
      setResult({ success: true, downloadUrl: URL.createObjectURL(blob), filename: 'edited.pdf' })
    } catch (err) {
      setResult({ success: false, error: err.message })
    } finally {
      setProcessing(false)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    const f = e.dataTransfer.files[0]
    if (f && f.type === 'application/pdf') {
      resetEditor()
      setFile(f)
    }
  }

  const removeAnnotation = (id) => {
    setAnnotations(prev => prev.filter(a => a.id !== id))
  }

  const startDrag = (ann, e) => {
    e.preventDefault()
    e.stopPropagation()
    const canvas = drawCanvasRef.current
    if (!canvas) return
    const rect = canvas.getBoundingClientRect()
    const scaleX = displayWidth > 0 ? pageWidth / displayWidth : 1
    const scaleY = displayHeight > 0 ? pageHeight / displayHeight : 1
    dragOffset.current = {
      x: (e.clientX - rect.left) * scaleX - ann.x,
      y: (e.clientY - rect.top) * scaleY - ann.y,
    }
    setDraggingAnn(ann.id)

    const onMove = (ev) => {
      setAnnotations(prev => prev.map(a =>
        a.id === ann.id ? {
          ...a,
          x: Math.max(0, (ev.clientX - rect.left) * scaleX - dragOffset.current.x),
          y: Math.max(0, (ev.clientY - rect.top) * scaleY - dragOffset.current.y),
        } : a
      ))
    }
    const onUp = () => {
      setDraggingAnn(null)
      window.removeEventListener('mousemove', onMove)
      window.removeEventListener('mouseup', onUp)
    }
    window.addEventListener('mousemove', onMove)
    window.addEventListener('mouseup', onUp)
  }

  const handleFontSizeChange = (size) => {
    setFontSize(size)
    setAnnotations(prev => prev.map(a =>
      a.id === selectedAnn && a.type === 'text' ? { ...a, fontSize: size } : a
    ))
  }

  const handleColorChange = (newColor) => {
    setColor(newColor)
    setShowColorPicker(false)
    setAnnotations(prev => prev.map(a =>
      a.id === selectedAnn && a.type === 'text' ? { ...a, color: newColor } : a
    ))
  }

  const startResize = (ann, e) => {
    e.preventDefault()
    e.stopPropagation()
    const startX = e.clientX
    const startY = e.clientY
    const startW = ann.width
    const startH = ann.height
    const rect = drawCanvasRef.current.getBoundingClientRect()
    const scaleX = displayWidth > 0 ? pageWidth / displayWidth : 1
    const scaleY = displayHeight > 0 ? pageHeight / displayHeight : 1

    const onMove = (ev) => {
      const dx = (ev.clientX - startX) * scaleX
      const dy = (ev.clientY - startY) * scaleY
      setAnnotations(prev => prev.map(a =>
        a.id === ann.id ? {
          ...a,
          width: Math.max(20, startW + dx),
          height: Math.max(20, startH + dy),
        } : a
      ))
    }
    const onUp = () => {
      window.removeEventListener('mousemove', onMove)
      window.removeEventListener('mouseup', onUp)
    }
    window.addEventListener('mousemove', onMove)
    window.addEventListener('mouseup', onUp)
  }

  const cursorClass = activeTool === 'pencil' ? 'cursor-crosshair' :
    activeTool === 'eraser' ? 'cursor-cell' :
    activeTool === 'text' ? 'cursor-text' : 'cursor-default'

  return (
    <div className="space-y-4">
      <input type="file" accept=".pdf" onChange={handleFileSelect} className="hidden" id="pdf-editor-upload" />
      {!file ? (
        <div className="dropzone" onDrop={handleDrop} onDragOver={(e) => e.preventDefault()}>
          <Upload className="w-12 h-12 mx-auto mb-4 text-gray-400" />
          <p className="text-gray-600 mb-2">Upload a PDF to start editing</p>
          <label htmlFor="pdf-editor-upload" className="btn-primary cursor-pointer inline-block">Select PDF</label>
        </div>
      ) : (
        <>
          {loadingPdf && (
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-4">
              <p className="text-blue-700 font-medium">Loading PDF...</p>
            </div>
          )}
          {renderError && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-4">
              <p className="text-red-700 font-medium">Error</p>
              <p className="text-red-600 text-sm mt-1">{renderError}</p>
            </div>
          )}

          <div className="bg-white rounded-lg shadow p-3 flex flex-wrap items-center gap-2">
            <div className="flex gap-1 border-r pr-2">
              {TOOLS.map((tool) => (
                <button
                  key={tool.id}
                  onClick={() => switchTool(tool.id)}
                  className={`p-2 rounded-lg transition-colors ${
                    activeTool === tool.id ? 'bg-primary-100 text-primary-700' : 'hover:bg-gray-100 text-gray-600'
                  }`}
                  title={tool.label}
                >
                  <tool.icon className="w-5 h-5" />
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2 border-r pr-2">
              <button
                onClick={() => setShowColorPicker(!showColorPicker)}
                className="w-8 h-8 rounded-full border-2 border-gray-300"
                style={{ backgroundColor: color }}
                title="Color"
              />
              {showColorPicker && (
                <div className="absolute mt-16 z-10 bg-white border rounded-lg shadow-lg p-2">
                  <input
                    type="color"
                    value={color}
                    onChange={(e) => handleColorChange(e.target.value)}
                    className="w-8 h-8 mb-2 cursor-pointer"
                  />
                  <div className="flex gap-1 flex-wrap" style={{ maxWidth: 200 }}>
                    {PRESET_COLORS.map(c => (
                      <button
                        key={c}
                        onClick={() => handleColorChange(c)}
                        className="w-6 h-6 rounded-full border border-gray-300 hover:scale-110 transition-transform"
                        style={{ backgroundColor: c }}
                      />
                    ))}
                  </div>
                </div>
              )}
              <button onClick={() => setStrokeWidth(Math.max(1, strokeWidth - 1))} className="p-1 hover:bg-gray-100 rounded" title="Decrease width">
                <Minus className="w-4 h-4" />
              </button>
              <span className="text-xs font-medium w-6 text-center">{strokeWidth}</span>
              <button onClick={() => setStrokeWidth(Math.min(20, strokeWidth + 1))} className="p-1 hover:bg-gray-100 rounded" title="Increase width">
                <Plus className="w-4 h-4" />
              </button>
            </div>

            <div className="flex items-center gap-2 border-r pr-2">
              <Type className="w-4 h-4 text-gray-500" />
                  <select
                    value={fontSize}
                    onChange={(e) => handleFontSizeChange(Number(e.target.value))}
                    className="text-sm border rounded px-2 py-1"
                  >
                    {[12, 14, 16, 18, 20, 24, 28, 32, 36, 48, 60, 72].map((s) => (
                      <option key={s} value={s}>{s}px</option>
                    ))}
                  </select>
            </div>

            <div className="flex items-center gap-1">
              <button onClick={handleUndo} className="p-2 hover:bg-gray-100 rounded text-gray-600" title="Undo">
                <Undo2 className="w-5 h-5" />
              </button>
            </div>

            {debugMsg && <div className="text-xs text-red-600 ml-2">{debugMsg}</div>}
            <div className="text-xs text-gray-400 ml-auto">Tool: {activeTool}</div>
          </div>

          {showSignatureModal && (
            <SignaturePad
              onConfirm={handleSignatureConfirm}
              onCancel={() => setShowSignatureModal(false)}
            />
          )}

          <div className="bg-white rounded-lg overflow-hidden relative">
            <div className="flex items-center justify-center bg-gray-100 text-xs text-gray-500 py-1">
              Page {currentPage + 1} of {pageCount}
              {enhancedPreview && <span className="ml-2 text-green-600 font-medium">Enhanced</span>}
            </div>
            <div ref={containerRef} className="relative inline-block" style={{ overflow: 'hidden' }}
              onMouseDown={handleMouseDown} onMouseMove={handleMouseMove} onMouseUp={handleMouseUp} onMouseLeave={handleMouseUp}
              onContextMenu={(e) => e.preventDefault()}>
              {currentPageImg && (
                <>
                  <img
                    src={enhancedPreview || currentPageImg}
                    alt={`Page ${currentPage + 1}`}
                    className="block select-none"
                    style={{ width: displayWidth || undefined, height: displayHeight || undefined }}
                    draggable={false}
                  />
                  <canvas
                    ref={drawCanvasRef}
                    className={`absolute top-0 left-0 ${cursorClass}`}
                    style={{
                      width: displayWidth || undefined,
                      height: displayHeight || undefined,
                      pointerEvents: 'none',
                    }}
                  />
                  <div
                    className="absolute top-0 left-0"
                    style={{
                      width: displayWidth || undefined,
                      height: displayHeight || undefined,
                      pointerEvents: 'auto',
                    }}
                  >
                    {annotations.filter(a => a.page === currentPage).map(ann => (
                      ann.type === 'text' ? (
                        selectedAnn === ann.id && activeTool === 'text' ? (
                          <input
                            key={ann.id}
                            type="text"
                            value={ann.text}
                            onChange={(e) => setAnnotations(prev => prev.map(a =>
                              a.id === ann.id ? { ...a, text: e.target.value } : a
                            ))}
                            onKeyDown={(e) => {
                              if (e.key === 'Escape') { setSelectedAnn(null); setActiveTool('pencil') }
                            }}
                            onMouseDown={(e) => e.stopPropagation()}
                            className="absolute"
                            style={{
                              left: ann.x,
                              top: ann.y,
                              fontSize: ann.fontSize,
                              color: ann.color,
                              fontFamily: 'Arial, sans-serif',
                              border: 'none', outline: 'none',
                              background: 'transparent',
                              padding: 0, margin: 0,
                              width: 200, minWidth: 50,
                            }}
                            autoFocus
                            placeholder="Type here..."
                          />
                        ) : (
                          <div
                            key={ann.id}
                            className={`absolute select-none group ${selectedAnn === ann.id ? 'ring-2 ring-blue-400' : ''}`}
                            style={{
                              left: ann.x,
                              top: ann.y,
                              fontSize: ann.fontSize,
                              color: ann.color,
                              fontFamily: 'Arial, sans-serif',
                              whiteSpace: 'nowrap',
                              cursor: 'grab',
                            }}
                            onMouseDown={(e) => startDrag(ann, e)}
                            onClick={(e) => { e.stopPropagation(); setSelectedAnn(ann.id); setActiveTool('text') }}
                          >
                            {ann.text || 'Text'}
                            <button
                              onClick={(e) => { e.stopPropagation(); removeAnnotation(ann.id); setSelectedAnn(null) }}
                              className="absolute -top-3 -right-3 bg-red-500 text-white rounded-full w-5 h-5 text-xs flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                            >
                              x
                            </button>
                          </div>
                        )
                      ) : ann.type === 'image' ? (
                        <div
                          key={ann.id}
                          className={`absolute group ${selectedAnn === ann.id ? 'ring-2 ring-blue-400' : ''}`}
                          style={{
                            left: ann.x,
                            top: ann.y,
                            width: ann.width,
                            height: ann.height,
                            cursor: draggingAnn === ann.id ? 'grabbing' : 'grab',
                          }}
                          onMouseDown={(e) => startDrag(ann, e)}
                          onClick={(e) => { e.stopPropagation(); setSelectedAnn(ann.id) }}
                        >
                          <img
                            src={ann.src}
                            alt="annotation"
                            style={{ width: '100%', height: '100%', pointerEvents: 'none' }}
                            draggable={false}
                          />
                          <button
                            onClick={(e) => { e.stopPropagation(); removeAnnotation(ann.id); setSelectedAnn(null) }}
                            className="absolute -top-2 -right-2 bg-red-500 text-white rounded-full w-5 h-5 text-xs flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                          >
                            x
                          </button>
                          <div
                            onMouseDown={(e) => startResize(ann, e)}
                            style={{
                              position: 'absolute', bottom: -5, right: -5,
                              width: 10, height: 10,
                              background: '#333', borderRadius: '50%',
                              cursor: 'nwse-resize',
                            }}
                          />
                        </div>
                      ) : null
                    ))}
                </div>
              </>
            )}
            </div>
          </div>

          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <button onClick={() => goToPage(-1)} disabled={currentPage === 0}
                className="btn-secondary py-1 px-3 disabled:opacity-50">
                <ChevronLeft className="w-4 h-4" />
              </button>
              <span className="text-sm font-medium">{currentPage + 1} / {pageCount}</span>
              <button onClick={() => goToPage(1)} disabled={currentPage >= pageCount - 1}
                className="btn-secondary py-1 px-3 disabled:opacity-50">
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
            <div className="flex gap-2">
              <label htmlFor="pdf-editor-upload" className="btn-secondary cursor-pointer py-2 px-4">
                <Upload className="w-4 h-4 mr-1 inline" /> Change PDF
              </label>
              <button onClick={handleApply} disabled={processing} className="btn-primary py-2 px-6">
                {processing ? 'Applying...' : 'Apply Changes'}
              </button>
            </div>
          </div>

          {result && result.success && result.downloadUrl && (
            <div className="bg-green-50 border border-green-200 rounded-lg p-6 text-center">
              <p className="text-green-700 font-medium mb-4">PDF Edited Successfully!</p>
              <a href={result.downloadUrl} download={result.filename}
                className="btn-primary inline-flex items-center gap-2">
                <Download className="w-4 h-4" /> Download Edited PDF
              </a>
            </div>
          )}
          {result && !result.success && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
              <p className="text-red-700 font-medium">Error</p>
              <p className="text-red-600 text-sm mt-1">{result.error}</p>
            </div>
          )}
        </>
      )}
    </div>
  )
}
