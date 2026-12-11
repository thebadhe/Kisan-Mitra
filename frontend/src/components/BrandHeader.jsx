import { Sprout } from 'lucide-react'

const LANGS = [
  { code: 'mr', label: 'मराठी' },
  { code: 'hi', label: 'हिन्दी' },
  { code: 'en', label: 'English' },
]

const SCREEN_LANG_ARIA = {
  mr: 'स्क्रीन भाषा',
  hi: 'स्क्रीन भाषा',
  en: 'Screen language',
}

export function ScreenLanguageSwitch({ lang, onChange, compact = false }) {
  return (
    <nav
      aria-label={SCREEN_LANG_ARIA[lang] || SCREEN_LANG_ARIA.en}
      className="inline-flex items-center p-0.5 sm:p-1 rounded-full bg-light-surface-container-low gap-0.5 sm:gap-1 border border-light-outline-variant/40"
    >
      {LANGS.map(({ code, label }) => {
        const active = lang === code
        return (
          <button
            key={code}
            type="button"
            aria-pressed={active}
            onClick={() => onChange(code)}
            className={`inline-flex items-center justify-center ${
              compact ? 'min-h-8 sm:min-h-9 px-2 sm:px-2.5 text-xs' : 'min-h-10 sm:min-h-11 px-3 sm:px-4 text-label-sm'
            } rounded-full font-body transition-colors duration-[var(--duration-state-change)] ease-[var(--ease-state-change)] ${
              active
                ? 'bg-light-primary text-light-on-primary shadow-xs'
                : 'bg-transparent text-light-on-surface hover:bg-light-surface-container'
            }`}
          >
            {label}
          </button>
        )
      })}
    </nav>
  )
}

export default function BrandHeader({ lang, onLangChange, onLogoClick, rightSlot }) {
  const isEn = lang === 'en'
  const brandName = isEn ? 'Kisan Mitra' : 'किसान मित्र'
  const subLabel = isEn ? 'FARMING ASSISTANT' : 'KISAN MITRA'
  return (
    <header className="w-full max-w-5xl mx-auto px-gutter-md md:px-page-margin py-3 md:py-gutter-md flex flex-wrap items-center justify-between gap-2 md:gap-gutter-md">
      <button
        type="button"
        onClick={onLogoClick}
        className="flex items-center gap-2.5 sm:gap-3 text-left min-h-11 rounded-md"
      >
        <span className="w-10 h-10 sm:w-11 sm:h-11 rounded-md bg-light-primary text-light-on-primary grid place-items-center shadow-sm shrink-0">
          <Sprout className="w-5 h-5 sm:w-6 sm:h-6" aria-hidden="true" />
        </span>
        <span className="flex flex-col">
          <span className="font-body text-headline-md text-light-on-surface leading-tight">
            {brandName}
          </span>
          <span className="font-mono text-mono-sm text-light-on-surface-variant tracking-wider">
            {subLabel}
          </span>
        </span>
      </button>

      <div className="flex flex-wrap items-center gap-2">
        {rightSlot}
        <ScreenLanguageSwitch lang={lang} onChange={onLangChange} />
      </div>
    </header>
  )
}
