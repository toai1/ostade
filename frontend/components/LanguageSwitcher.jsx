'use client'

import { Globe, ChevronDown } from 'lucide-react'
import { LANGUAGES } from '@/lib/locale'
import { useI18n } from '@/lib/i18n'

export default function LanguageSwitcher({ className = '', compact = false }) {
  const { lang, setLang } = useI18n()

  return (
    <div className={`relative inline-flex items-center ${className}`} data-no-translate>
      <Globe className="pointer-events-none absolute start-2.5 w-3.5 h-3.5 text-primary-400" />
      <select
        value={lang}
        onChange={(event) => setLang(event.target.value)}
        aria-label="Language"
        title="Language"
        className={`appearance-none bg-white/80 hover:bg-white border border-primary-100 hover:border-primary-200 rounded-lg ps-8 pe-7 py-2 text-xs font-medium text-primary-700 focus:ring-2 focus:ring-primary-600 outline-none cursor-pointer transition-colors`}
      >
        {LANGUAGES.map((language) => (
          <option key={language.code} value={language.code}>
            {compact ? language.short : `${language.short} · ${language.label}`}
          </option>
        ))}
      </select>
      <ChevronDown className="pointer-events-none absolute end-2 w-3 h-3 text-primary-400" />
    </div>
  )
}
