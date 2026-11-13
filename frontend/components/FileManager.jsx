'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import {
  FileText, FileDigit, Merge, Scissors, Archive, FileImage, ImagePlus, ScanText,
  Upload, Loader2, Download, Trash2, ShieldCheck, FolderLock, X, Check, HardDrive
} from 'lucide-react'
import { api, downloadFile } from '@/lib/api'
import { formatBytes, fileKind, timeAgo } from '@/lib/ui'

const BASE = process.env.NEXT_PUBLIC_API_URL || ''

const TOOLS = [
  { id: 'to-word', label: 'PDF to Word', icon: FileText, url: '/api/conversions/pdf/to-word', ext: '.docx', accept: '.pdf', multi: false, hint: 'Convert a PDF into an editable Word document.' },
  { id: 'word-to-pdf', label: 'Word to PDF', icon: FileDigit, url: '/api/conversions/doc/to-pdf', ext: '.pdf', accept: '.doc,.docx,.txt,.md', multi: false, hint: 'Turn a Word or text file into a PDF.' },
  { id: 'merge', label: 'Merge PDF', icon: Merge, url: '/api/conversions/pdf/merge', ext: '.pdf', accept: '.pdf', multi: true, hint: 'Combine several PDFs into one document, in order.' },
  { id: 'split', label: 'Split PDF', icon: Scissors, url: '/api/conversions/pdf/split', ext: '.zip', accept: '.pdf', multi: false, hint: 'Explode every page into its own PDF, delivered as a ZIP.' },
  { id: 'compress', label: 'Compress PDF', icon: Archive, url: '/api/conversions/pdf/compress', ext: '.pdf', accept: '.pdf', multi: false, options: ['quality'], hint: 'Shrink a PDF for filing or email.' },
  { id: 'to-images', label: 'PDF to Images', icon: FileImage, url: '/api/conversions/pdf/to-images', ext: '.zip', accept: '.pdf', multi: false, options: ['dpi'], hint: 'Render each page as a JPG inside a ZIP.' },
  { id: 'from-images', label: 'Images to PDF', icon: ImagePlus, url: '/api/conversions/images/to-pdf', ext: '.pdf', accept: 'image/*', multi: true, hint: 'Bundle scans or photos into a single PDF.' },
  { id: 'extract-text', label: 'OCR / Extract text', icon: ScanText, url: '/api/ocr/extract-text', ext: '.txt', accept: 'image/*,.pdf', multi: false, options: ['language'], hint: 'Read text from a scan — Arabic and 30+ languages.' },
]

const LANGUAGES = [
  { code: 'ara', label: 'Arabic' },
  { code: 'eng', label: 'English' },
  { code: 'fra', label: 'French' },
  { code: 'rus', label: 'Russian' },
  { code: 'chi_sim', label: 'Chinese' },
  { code: 'spa', label: 'Spanish' },
]

export default function FileManager() {
  const [toolId, setToolId] = useState('to-word')
  const [files, setFiles] = useState([])
  const [quality, setQuality] = useState('medium')
  const [dpi, setDpi] = useState(150)
  const [language, setLanguage] = useState('ara')
  const [processing, setProcessing] = useState(false)
  const [result, setResult] = useState(null)
  const [ocrText, setOcrText] = useState('')
  const [error, setError] = useState('')
  const [dragging, setDragging] = useState(false)
  const [savedNote, setSavedNote] = useState('')
  const inputRef = useRef(null)
  const dropRef = useRef(null)

  // The tool panel sits low on the page, so on smaller windows the selected
  // file and the Process button can be below the fold. Bring the dropzone into
  // view whenever the user picks a tool or selects a file.
  const revealTool = () => {
    requestAnimationFrame(() => {
      dropRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    })
  }

  const [library, setLibrary] = useState([])
  const [libraryMeta, setLibraryMeta] = useState({ total_size: 0, storage_dir: '' })
  const [libraryLoading, setLibraryLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const libraryInput = useRef(null)

  const tool = useMemo(() => TOOLS.find((t) => t.id === toolId) || TOOLS[0], [toolId])

  const loadLibrary = async () => {
    setLibraryLoading(true)
    try {
      const data = await api('/api/library')
      setLibrary(data.files)
      setLibraryMeta({ total_size: data.total_size, storage_dir: data.storage_dir })
    } catch (err) {
      setError(err.message)
    } finally {
      setLibraryLoading(false)
    }
  }

  useEffect(() => {
    loadLibrary()
  }, [])

  const pickFiles = (incoming) => {
    const list = Array.from(incoming || [])
    if (list.length === 0) return
    setResult(null)
    setOcrText('')
    setError('')
    setSavedNote('')
    setFiles(tool.multi ? list : [list[0]])
    revealTool()
  }

  const onDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    pickFiles(e.dataTransfer.files)
  }

  const outputName = () => {
    const base = (files[0]?.name || 'document').replace(/\.[^.]+$/, '')
    return `${base}-${tool.id}${tool.ext}`
  }

  const saveToLibrary = async (blob, filename) => {
    try {
      const form = new FormData()
      form.append('file', new File([blob], filename, { type: blob.type || 'application/octet-stream' }))
      form.append('tool', tool.label)
      await api('/api/library/upload', { method: 'POST', formData: form })
      setSavedNote('Saved to your local library')
      loadLibrary()
    } catch {
      setSavedNote('Converted, but could not save it to the library')
    }
  }

  const process = async () => {
    if (files.length === 0) return
    setProcessing(true)
    setError('')
    setResult(null)
    setOcrText('')
    setSavedNote('')

    const form = new FormData()
    if (tool.multi) files.forEach((f) => form.append('files', f))
    else form.append('file', files[0])

    if (tool.id === 'split') form.append('pages', 'all')
    if (tool.options?.includes('quality')) form.append('quality', quality)
    if (tool.options?.includes('dpi')) form.append('dpi', String(dpi))
    if (tool.options?.includes('language')) form.append('language', language)

    try {
      const res = await fetch(`${BASE}${tool.url}`, { method: 'POST', body: form })
      if (!res.ok) {
        const text = await res.text().catch(() => '')
        throw new Error(text.slice(0, 180) || `Conversion failed (${res.status})`)
      }

      if (tool.id === 'extract-text') {
        const data = await res.json()
        setOcrText(data.text || '')
        setResult({ text: true })
      } else {
        const blob = await res.blob()
        const filename = outputName()
        setResult({ url: URL.createObjectURL(blob), filename, size: blob.size })
        await saveToLibrary(blob, filename)
      }
    } catch (err) {
      setError(err.message || 'Conversion failed')
    } finally {
      setProcessing(false)
    }
  }

  const uploadToLibrary = async (fileList) => {
    const list = Array.from(fileList || [])
    if (list.length === 0) return
    setUploading(true)
    setError('')
    try {
      for (const file of list) {
        const form = new FormData()
        form.append('file', file)
        form.append('tool', 'Uploaded document')
        await api('/api/library/upload', { method: 'POST', formData: form })
      }
      await loadLibrary()
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
      if (libraryInput.current) libraryInput.current.value = ''
    }
  }

  const removeAsset = async (asset) => {
    if (!window.confirm(`Delete "${asset.filename}" from this device?`)) return
    try {
      await api(`/api/library/${asset.id}`, { method: 'DELETE' })
      setLibrary((prev) => prev.filter((a) => a.id !== asset.id))
      setLibraryMeta((prev) => ({ ...prev, total_size: Math.max(0, prev.total_size - asset.size) }))
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-primary-100 p-5">
        <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
          <div>
            <h2 className="text-lg font-serif font-bold text-primary-900 flex items-center gap-2">
              <FolderLock className="w-5 h-5 text-accent-600" /> FileManager
            </h2>
            <p className="text-xs text-primary-500 mt-1">The document engine runs locally. Nothing is sent to a server.</p>
          </div>
          <span className="inline-flex items-center gap-1.5 text-[11px] bg-emerald-50 text-emerald-700 border border-emerald-100 px-2.5 py-1 rounded-full">
            <ShieldCheck className="w-3.5 h-3.5" /> On this device
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {TOOLS.map((item) => (
            <button
              key={item.id}
              onClick={() => { setToolId(item.id); setFiles([]); setResult(null); setOcrText(''); setError(''); revealTool() }}
              className={`flex flex-col items-start gap-2 rounded-lg border p-3 text-left transition-colors ${
                toolId === item.id
                  ? 'border-primary-800 bg-primary-50'
                  : 'border-primary-100 hover:border-primary-300 bg-white'
              }`}
            >
              <item.icon className={`w-4 h-4 ${toolId === item.id ? 'text-primary-800' : 'text-primary-400'}`} />
              <span className={`text-xs font-medium ${toolId === item.id ? 'text-primary-900' : 'text-primary-600'}`}>{item.label}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="bg-white rounded-xl border border-primary-100 p-5">
        <div className="flex items-start justify-between gap-3 mb-3">
          <h3 className="font-semibold text-primary-900">{tool.label}</h3>
          <p className="text-xs text-primary-400 text-right max-w-sm">{tool.hint}</p>
        </div>

        <div
          ref={dropRef}
          className={`dropzone ${dragging ? 'active' : ''} ${files.length > 0 ? 'has-files' : ''}`}
          onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          onClick={() => inputRef.current?.click()}
        >
          {files.length > 0 ? (
            <>
              <Check className="w-7 h-7 text-emerald-600 mx-auto mb-2" />
              <p className="text-sm font-medium text-emerald-900">
                {files.length} file(s) ready — click to choose another
              </p>
              <ul className="text-xs text-emerald-800 mt-1 space-y-0.5">
                {files.map((f, i) => (
                  <li key={i} className="truncate max-w-2xl mx-auto">{f.name} · {formatBytes(f.size)}</li>
                ))}
              </ul>
            </>
          ) : (
            <>
              <Upload className="w-7 h-7 text-primary-300 mx-auto mb-2" />
              <p className="text-sm font-medium text-primary-800">
                {tool.multi ? 'Drop files here or click to browse' : 'Drop a file here or click to browse'}
              </p>
              <p className="text-xs text-primary-400 mt-1">Accepted: {tool.accept}</p>
            </>
          )}
          <input
            ref={inputRef}
            type="file"
            accept={tool.accept}
            multiple={tool.multi}
            className="hidden"
            onChange={(e) => pickFiles(e.target.files)}
          />
        </div>

        {files.length > 0 && (
          <div className="mt-3 bg-primary-50 border border-primary-100 rounded-lg p-3">
            <div className="flex items-center justify-between mb-1">
              <p className="text-xs font-medium text-primary-700 flex items-center gap-1"><Check className="w-3.5 h-3.5" /> {files.length} file(s) ready</p>
              <button onClick={() => setFiles([])} className="text-primary-400 hover:text-primary-800"><X className="w-4 h-4" /></button>
            </div>
            <ul className="text-xs text-primary-600 space-y-0.5">
              {files.map((f, i) => <li key={i} className="truncate">{f.name} · {formatBytes(f.size)}</li>)}
            </ul>
          </div>
        )}

        <div className="flex flex-wrap items-end gap-3 mt-4">
          {tool.options?.includes('quality') && (
            <label className="text-xs text-primary-600">
              Compression
              <select value={quality} onChange={(e) => setQuality(e.target.value)} className="block mt-1 border border-primary-200 rounded-lg px-2 py-1.5 text-sm text-primary-800">
                <option value="low">Maximum (smaller file)</option>
                <option value="medium">Balanced</option>
                <option value="high">High quality</option>
              </select>
            </label>
          )}
          {tool.options?.includes('dpi') && (
            <label className="text-xs text-primary-600">
              Resolution
              <select value={dpi} onChange={(e) => setDpi(Number(e.target.value))} className="block mt-1 border border-primary-200 rounded-lg px-2 py-1.5 text-sm text-primary-800">
                <option value={100}>100 dpi</option>
                <option value={150}>150 dpi</option>
                <option value={300}>300 dpi (print)</option>
              </select>
            </label>
          )}
          {tool.options?.includes('language') && (
            <label className="text-xs text-primary-600">
              OCR language
              <select value={language} onChange={(e) => setLanguage(e.target.value)} className="block mt-1 border border-primary-200 rounded-lg px-2 py-1.5 text-sm text-primary-800">
                {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
              </select>
            </label>
          )}

          <button
            onClick={process}
            disabled={files.length === 0 || processing}
            className="btn-primary text-sm py-2.5 px-5 flex items-center gap-2 disabled:opacity-50 ml-auto"
          >
            {processing ? <><Loader2 className="w-4 h-4 animate-spin" /> Processing…</> : 'Process file'}
          </button>
        </div>

        {error && <div className="mt-3 text-sm text-red-700 bg-red-50 border border-red-100 rounded-lg p-3">{error}</div>}

        {result?.url && (
          <div className="mt-4 bg-emerald-50 border border-emerald-100 rounded-lg p-4 flex flex-wrap items-center gap-3">
            <Check className="w-5 h-5 text-emerald-600" />
            <div className="flex-1 min-w-0">
              <p data-no-translate className="text-sm font-medium text-emerald-900 truncate">{result.filename}</p>
              <p className="text-xs text-emerald-700">{formatBytes(result.size)} {savedNote ? `· ${savedNote}` : ''}</p>
            </div>
            <a href={result.url} download={result.filename} className="bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold px-3 py-2 rounded-lg flex items-center gap-1.5">
              <Download className="w-3.5 h-3.5" /> Download
            </a>
          </div>
        )}

        {result?.text && (
          <div className="mt-4">
            <div className="flex items-center justify-between mb-1">
              <p className="text-sm font-medium text-primary-800">Extracted text</p>
              <button onClick={() => navigator.clipboard?.writeText(ocrText)} className="text-xs text-primary-500 hover:text-primary-800">Copy</button>
            </div>
            <textarea readOnly value={ocrText} rows={8} className="w-full text-sm border border-primary-200 rounded-lg p-3 text-primary-800 bg-primary-50/40" />
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border border-primary-100 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="font-semibold text-primary-900 flex items-center gap-2"><HardDrive className="w-4 h-4 text-primary-500" /> Your local library</h3>
            <p className="text-xs text-primary-400 mt-0.5">
              {library.length} file(s) · {formatBytes(libraryMeta.total_size)} stored on this device
            </p>
          </div>
          <div>
            <input ref={libraryInput} type="file" multiple className="hidden" onChange={(e) => uploadToLibrary(e.target.files)} />
            <button
              onClick={() => libraryInput.current?.click()}
              disabled={uploading}
              className="btn-secondary text-sm py-2 flex items-center gap-2 disabled:opacity-60"
            >
              {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />} Add documents
            </button>
          </div>
        </div>

        {libraryLoading ? (
          <p className="text-sm text-primary-400 flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin" /> Reading library…</p>
        ) : library.length === 0 ? (
          <div className="text-center py-8 border border-dashed border-primary-200 rounded-lg">
            <FolderLock className="w-7 h-7 text-primary-200 mx-auto mb-2" />
            <p className="text-sm text-primary-600 font-medium">Your library is empty</p>
            <p className="text-xs text-primary-400 mt-1">Converted files are added here automatically, or add your own documents.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-[11px] uppercase tracking-wide text-primary-400 border-b border-primary-100">
                  <th className="py-2 pr-3">File</th>
                  <th className="py-2 pr-3">Type</th>
                  <th className="py-2 pr-3">Size</th>
                  <th className="py-2 pr-3">Added</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {library.map((asset) => (
                  <tr key={asset.id} className="border-b border-primary-50 last:border-0">
                    <td className="py-2.5 pr-3">
                      <span data-no-translate className="font-medium text-primary-900 block truncate max-w-[240px]">{asset.filename}</span>
                    </td>
                    <td className="py-2.5 pr-3 text-primary-500">{fileKind(asset.filename)}</td>
                    <td className="py-2.5 pr-3 text-primary-500">{formatBytes(asset.size)}</td>
                    <td className="py-2.5 pr-3 text-primary-400 text-xs">{timeAgo(asset.created_at)}</td>
                    <td className="py-2.5 text-right whitespace-nowrap">
                      <button
                        onClick={() => downloadFile(`/api/library/${asset.id}/download`, asset.filename)}
                        className="p-1.5 text-primary-400 hover:text-primary-800 inline-flex"
                        title="Download"
                      >
                        <Download className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => removeAsset(asset)}
                        className="p-1.5 text-primary-400 hover:text-red-600 inline-flex"
                        title="Delete from this device"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {libraryMeta.storage_dir && (
          <p className="text-[11px] text-primary-300 mt-3 break-all">Local folder: {libraryMeta.storage_dir}</p>
        )}
      </div>
    </div>
  )
}
