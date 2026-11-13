'use client'

import { useEffect } from 'react'

/**
 * Desktop safety net: in Electron a file dropped outside a dropzone makes the
 * window navigate to the file itself. Cancel that at the window level. The
 * FileManager dropzone still handles its own drops because it calls
 * preventDefault() and processes the files first.
 */
export default function DropGuard() {
  useEffect(() => {
    const prevent = (e) => e.preventDefault()
    window.addEventListener('dragover', prevent)
    window.addEventListener('drop', prevent)
    return () => {
      window.removeEventListener('dragover', prevent)
      window.removeEventListener('drop', prevent)
    }
  }, [])

  return null
}
