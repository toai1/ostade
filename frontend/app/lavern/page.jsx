'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

// Lavern was renamed to Ostade. Keep the old address working for bookmarks.
export default function LavernRedirect() {
  const router = useRouter()
  useEffect(() => {
    router.replace('/ostade/')
  }, [router])
  return null
}
