'use client'

import { useEffect, useState } from 'react'

/**
 * Launch welcome: a cinematic splash with a hand-drawn
 * scales-of-justice animation, floating gold particles and staged text,
 * orchestrated entirely with CSS keyframes. Shows on every launch,
 * skippable with a click, and fades away on its own.
 */
export default function WelcomeSplash() {
  const [show, setShow] = useState(false)
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    setMounted(true)
    setShow(true)
    const t = setTimeout(() => done(), 6250)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const done = () => {
    setShow(false)
  }

  if (!mounted || !show) return null

  return (
    <div
      className="ostade-welcome"
      onAnimationEnd={(e) => { if (e.animationName === 'ostade-exit') done() }}
      onClick={done}
    >
      <div className="ostade-welcome-glow ostade-welcome-glow-a" />
      <div className="ostade-welcome-glow ostade-welcome-glow-b" />

      {/* rising gold particles */}
      {Array.from({ length: 26 }, (_, i) => {
        const left = (i * 37.7 + 13) % 100
        const delay = (i % 9) * 0.55
        const duration = 7 + (i % 5) * 1.6
        const size = 3 + (i % 3) * 2
        const drift = ((i % 7) - 3) * 14
        return (
          <span
            key={i}
            className="ostade-particle"
            style={{
              left: `${left}%`,
              width: size,
              height: size,
              animationDuration: `${duration}s`,
              animationDelay: `${delay - 1.5}s`,
              ['--drift']: `${drift}px`,
            }}
          />
        )
      })}

      <div className="ostade-welcome-content">
        {/* animated scales logo */}
        <div className="ostade-welcome-logo">
          <span className="ostade-welcome-ring" />
          <span className="ostade-welcome-ring ostade-welcome-ring-late" />
          <div className="ostade-welcome-badge">
            <svg
              className="ostade-welcome-scales"
              viewBox="0 0 24 24"
              fill="none"
              pathLength="1"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path className="s-pillar" d="M12 3v18M8 21h8" pathLength="1" stroke="#dfb238" strokeWidth="1.6" />
              <path className="s-beam" d="M4 7h16" pathLength="1" stroke="#dfb238" strokeWidth="1.6" />
              <path className="s-pan" d="M4 7 2.5 12a2.5 2.5 0 0 0 3 0L4 7Z" pathLength="1" stroke="#dfb238" strokeWidth="1.4" />
              <path className="s-pan" d="M20 7 18.5 12a2.5 2.5 0 0 0 3 0L20 7Z" pathLength="1" stroke="#dfb238" strokeWidth="1.4" />
              <circle className="s-knob" cx="12" cy="2.6" r="0.6" pathLength="1" stroke="#dfb238" strokeWidth="1.2" />
            </svg>
          </div>
        </div>

        <h1 className="ostade-welcome-title">Welcome to Ostade</h1>
        <p className="ostade-welcome-tagline">The private network for lawyers</p>
        <div className="ostade-welcome-divider" />
        <p className="ostade-welcome-sub">Publish legal insight · Find a colleague · Manage your files locally and safely</p>
      </div>

      <button className="ostade-welcome-skip" onClick={done} type="button" aria-label="Skip welcome">
        Skip
      </button>
    </div>
  )
}
