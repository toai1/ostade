'use client'

export default function LogoIcon({ size = 40, className = '' }) {
  return (
    <div className={`relative flex-shrink-0 ${className}`} style={{ width: size, height: size }}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <linearGradient id="cx-bg" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
            <stop stopColor="#6366F1" />
            <stop offset="1" stopColor="#A855F7" />
          </linearGradient>
          <linearGradient id="cx-accent" x1="0" y1="0" x2="0" y2="40" gradientUnits="userSpaceOnUse">
            <stop stopColor="#C084FC" />
            <stop offset="1" stopColor="#E879F9" />
          </linearGradient>
        </defs>

        {/* Background rounded rect with subtle border glow */}
        <rect width="40" height="40" rx="9" fill="url(#cx-bg)" />
        <rect x="0.5" y="0.5" width="39" height="39" rx="8.5" stroke="white" strokeOpacity="0.15" />

        {/* Stylized "C" — open arc */}
        <path
          d="M28 14C23 10 16 12 16 20S23 30 28 26"
          stroke="white"
          strokeWidth="3"
          strokeLinecap="round"
          fill="none"
        />

        {/* Stylized "X" — crossing strokes with arrow flourish */}
        <path
          d="M24 14L34 24"
          stroke="white"
          strokeWidth="3"
          strokeLinecap="round"
        />
        <path
          d="M34 14L24 24"
          stroke="white"
          strokeWidth="3"
          strokeLinecap="round"
        />

        {/* Arrow flourish on X */}
        <path
          d="M32.5 13L34 14L32.5 15.5"
          stroke="white"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  )
}
