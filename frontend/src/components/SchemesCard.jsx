import { useCallback, useEffect, useRef, useState } from 'react'
import {
  BadgeCheck,
  CheckSquare,
  ChevronDown,
  ChevronRight,
  CreditCard,
  Droplets,
  ExternalLink,
  FileText,
  FlaskConical,
  Landmark,
  Lock,
  MessageCircle,
  Shield,
  Square,
  Sun,
  Volume2,
  Wallet,
  X,
} from 'lucide-react'
import { getSchemes } from '../services/api.js'

export const SCHEME_ICONS = {
  wallet: Wallet,
  shield: Shield,
  droplets: Droplets,
  sun: Sun,
  card: CreditCard,
  flask: FlaskConical,
}

export const SCHEME_COPY = {
  mr: {
    title: 'तुमच्यासाठी सरकारी योजना',
    sub: 'तुमच्या प्रोफाइलनुसार निवडलेल्या योजना',
    topMatch: 'प्रमुख शिफारस',
    verified: 'तपासले',
    explain: 'माहिती ऐका',
    fill: 'फॉर्म मदत',
    listenScheme: 'ऐका',
    stopScheme: 'थांबवा',
    showAll: count => `सर्व (${count})`,
    showLess: 'कमी दाखवा',
    benefit: 'फायदा',
    eligibility: 'कोण पात्र आहे',
    apply: 'अर्ज कुठे करावा',
    documents: 'लागणारी कागदपत्रे',
    fields: 'फॉर्ममधील माहिती',
    fromProfile: 'प्रोफाइलमधून भरले',
    fillOnPortal: 'फक्त अधिकृत पोर्टलवर भरा',
    privacy: 'आधार, बँक तपशील व ओटीपी कधीही चॅटमध्ये किंवा कोणालाही सांगू नका. ते फक्त अधिकृत सरकारी पोर्टलवर भरा.',
    openPortal: 'अधिकृत पोर्टल उघडा',
    askHelp: 'फॉर्म आवाजात समजावून सांगा',
    close: 'बंद करा',
    ready: 'तयार',
    explainQ: name => `${name} योजनेची संपूर्ण माहिती सांगा: फायदा, पात्रता, कागदपत्रे आणि अर्ज कसा करावा.`,
    fillQ: name => `${name} योजनेचा अर्ज भरण्यासाठी मला टप्प्याटप्प्याने मदत करा.`,
    loadErr: 'योजना आत्ता लोड होऊ शकल्या नाहीत.',
  },
  hi: {
    title: 'आपके लिए सरकारी योजनाएं',
    sub: 'आपकी प्रोफाइल के अनुसार चुनी गई योजनाएं',
    topMatch: 'प्रमुख सुझाव',
    verified: 'जांचा गया',
    explain: 'जानकारी सुनें',
    fill: 'फॉर्म मदद',
    listenScheme: 'सुनें',
    stopScheme: 'रोकें',
    showAll: count => `सभी (${count})`,
    showLess: 'कम दिखाएं',
    benefit: 'लाभ',
    eligibility: 'कौन पात्र है',
    apply: 'आवेदन कहां करें',
    documents: 'जरूरी दस्तावेज',
    fields: 'फॉर्म की जानकारी',
    fromProfile: 'प्रोफाइल से भरा',
    fillOnPortal: 'केवल सरकारी पोर्टल पर भरें',
    privacy: 'आधार, बैंक विवरण और ओटीपी कभी चैट में या किसी को न बताएं। इन्हें केवल सरकारी पोर्टल पर भरें।',
    openPortal: 'सरकारी पोर्टल खोलें',
    askHelp: 'फॉर्म आवाज में समझाएं',
    close: 'बंद करें',
    ready: 'तैयार',
    explainQ: name => `${name} योजना की पूरी जानकारी दें: लाभ, पात्रता, दस्तावेज और आवेदन कैसे करें।`,
    fillQ: name => `${name} योजना का फॉर्म भरने में मेरी कदम-दर-कदम मदद करें।`,
    loadErr: 'योजनाएं अभी लोड नहीं हो सकीं।',
  },
  en: {
    title: 'Government Schemes for You',
    sub: 'Matched to your farm profile',
    topMatch: 'Top match',
    verified: 'Verified',
    explain: 'Explain',
    fill: 'Form guide',
    listenScheme: 'Listen',
    stopScheme: 'Stop',
    showAll: count => `All (${count})`,
    showLess: 'Show less',
    benefit: 'Benefit',
    eligibility: 'Who can apply',
    apply: 'Where to apply',
    documents: 'Documents needed',
    fields: 'Form fields',
    fromProfile: 'From your profile',
    fillOnPortal: 'Fill only on the official portal',
    privacy: 'Never share Aadhaar, bank details or OTP in chat or with anyone. Enter them only on the official government portal.',
    openPortal: 'Open official portal',
    askHelp: 'Explain form by voice',
    close: 'Close',
    ready: 'ready',
    explainQ: name => `Explain the ${name} scheme in detail: benefit, eligibility, documents and how to apply.`,
    fillQ: name => `Help me fill the ${name} application form step by step.`,
    loadErr: 'Could not load schemes right now.',
  },
}

function docsKey(id) {
  return `km_scheme_docs_${id}`
}

export function buildSchemeSpeechSegments(scheme, t) {
  if (!scheme) return []
  return [
    { key: 'scheme-name', text: scheme.name },
    { key: 'scheme-benefit', text: `${t.benefit}. ${scheme.benefit}` },
    { key: 'scheme-eligibility', text: `${t.eligibility}. ${scheme.eligibility}` },
    { key: 'scheme-apply', text: `${t.apply}. ${scheme.apply}` },
  ]
}

export function SchemeActionBanner({ scheme, lang, onOpenForm }) {
  if (!scheme) return null
  const t = SCHEME_COPY[lang] || SCHEME_COPY.en
  const Icon = SCHEME_ICONS[scheme.icon] || Landmark
  return (
    <div className="rounded-lg bg-light-surface-container-lowest border border-light-primary/25 p-3 flex flex-wrap items-center justify-between gap-3">
      <div className="flex items-center gap-2.5 min-w-0">
        <span className="w-9 h-9 rounded-full bg-light-secondary-container text-light-primary grid place-items-center shrink-0">
          <Icon className="w-4 h-4" aria-hidden="true" />
        </span>
        <div className="min-w-0">
          <span className="block font-body text-label-lg text-light-on-surface truncate">
            {scheme.name}
          </span>
          <span className="inline-flex items-center gap-1 font-body text-xs text-light-primary">
            <BadgeCheck className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
            {t.verified} • {scheme.reason}
          </span>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => onOpenForm?.(scheme)}
          className="inline-flex items-center gap-1.5 min-h-[38px] px-3.5 rounded-full bg-light-secondary-container hover:bg-light-surface-container-high text-light-on-secondary-container font-body text-xs sm:text-label-sm font-semibold transition-colors"
        >
          <FileText className="w-3.5 h-3.5" aria-hidden="true" />
          <span>{t.fill}</span>
        </button>
        <a
          href={scheme.url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 min-h-[38px] px-3.5 rounded-full bg-light-primary text-light-on-primary font-body text-xs sm:text-label-sm font-semibold"
        >
          <span>{t.openPortal}</span>
          <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
        </a>
      </div>
    </div>
  )
}

export function FormHelper({
  scheme,
  lang = 'en',
  t: tProp,
  onClose,
  onAsk,
  autoSpeakOnOpen = false,
  onSpeakSegments,
  onStopAudio,
  activeSpeechKey,
  activeMessageId,
  voiceState,
}) {
  const t = tProp || SCHEME_COPY[lang] || SCHEME_COPY.en
  const modalMsgId = `scheme-modal-${scheme.id}`
  const isPlayingThisModal = voiceState === 'speaking' && activeMessageId === modalMsgId
  const isPlayingRef = useRef(false)
  isPlayingRef.current = isPlayingThisModal

  const [checked, setChecked] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(docsKey(scheme.id)) || '[]')
    } catch {
      return []
    }
  })
  const [values, setValues] = useState(() =>
    Object.fromEntries((scheme.fields || []).map(f => [f.key, f.value || ''])),
  )
  const [openHelp, setOpenHelp] = useState(null)

  const playFromIndex = useCallback(
    (startIndex = 0) => {
      if (!onSpeakSegments) return
      const segs = buildSchemeSpeechSegments(scheme, t)
      onSpeakSegments(segs, lang, {
        messageId: modalMsgId,
        startIndex,
        autoListenAfter: false,
      })
    },
    [lang, modalMsgId, onSpeakSegments, scheme, t],
  )

  const handleClose = useCallback(() => {
    if (isPlayingRef.current) {
      onStopAudio?.()
    }
    onClose()
  }, [onClose, onStopAudio])

  useEffect(() => {
    localStorage.setItem(docsKey(scheme.id), JSON.stringify(checked))
  }, [checked, scheme.id])

  useEffect(() => {
    if (autoSpeakOnOpen && onSpeakSegments) {
      playFromIndex(0)
    }
    return () => {
      if (isPlayingRef.current) {
        onStopAudio?.()
      }
    }
    // Run once when this scheme modal mounts
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scheme.id])

  useEffect(() => {
    const onKey = e => e.key === 'Escape' && handleClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [handleClose])

  const toggleDoc = d => setChecked(prev => (prev.includes(d) ? prev.filter(x => x !== d) : [...prev, d]))
  const Icon = SCHEME_ICONS[scheme.icon] || Landmark
  const hlRow = key =>
    isPlayingThisModal && activeSpeechKey === key
      ? 'bg-light-secondary-container/80 ring-1 ring-light-primary/40 rounded-md px-2 py-1 -mx-2 transition-colors'
      : 'rounded-md px-2 py-1 -mx-2 transition-colors'

  return (
    <div
      className="fixed inset-0 z-50 bg-black/45 flex items-end sm:items-center justify-center p-0 sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="scheme-helper-title"
      onClick={handleClose}
    >
      <div
        className="w-full sm:max-w-2xl max-h-[92vh] overflow-y-auto bg-light-surface-container-lowest rounded-t-2xl sm:rounded-2xl shadow-xl flex flex-col"
        onClick={e => e.stopPropagation()}
      >
        <header className="sticky top-0 bg-light-surface-container-lowest border-b border-light-outline-variant/40 px-4 sm:px-6 py-3.5 flex items-start justify-between gap-3 z-10">
          <div
            onClick={() => playFromIndex(0)}
            className={`flex items-start gap-3 min-w-0 cursor-pointer ${
              isPlayingThisModal && activeSpeechKey === 'scheme-name'
                ? 'bg-light-secondary-container/75 rounded-md px-1.5 py-0.5'
                : ''
            }`}
          >
            <span className="w-10 h-10 rounded-full bg-light-secondary-container text-light-primary grid place-items-center shrink-0">
              <Icon className="w-5 h-5" aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <h2 id="scheme-helper-title" className="font-body text-title-md text-light-on-surface">
                {scheme.name}
              </h2>
              <p className="font-body text-label-sm text-light-on-surface-variant inline-flex items-center gap-1">
                <BadgeCheck className="w-3.5 h-3.5 text-light-primary" aria-hidden="true" />
                {t.verified} {scheme.verified_as_of}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            {onSpeakSegments && (
              <button
                type="button"
                onClick={() => (isPlayingThisModal ? onStopAudio?.() : playFromIndex(0))}
                className={`inline-flex items-center gap-1.5 min-h-[40px] px-3 rounded-full font-body text-xs sm:text-label-sm font-semibold transition-colors ${
                  isPlayingThisModal
                    ? 'bg-light-primary text-light-on-primary'
                    : 'bg-light-secondary-container text-light-on-secondary-container hover:bg-light-surface-container-high'
                }`}
              >
                {isPlayingThisModal ? (
                  <>
                    <Square className="w-3.5 h-3.5 fill-current" aria-hidden="true" />
                    <span>{t.stopScheme}</span>
                  </>
                ) : (
                  <>
                    <Volume2 className="w-4 h-4" aria-hidden="true" />
                    <span>{t.listenScheme}</span>
                  </>
                )}
              </button>
            )}
            <button
              type="button"
              onClick={handleClose}
              aria-label={t.close}
              className="min-w-[40px] min-h-[40px] grid place-items-center rounded-full hover:bg-light-surface-variant"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </header>

        <div className="px-4 sm:px-6 py-4 flex flex-col gap-4">
          <section className="grid gap-2 bg-light-surface-container-low rounded-lg p-3.5">
            <InfoRow
              label={t.benefit}
              text={scheme.benefit}
              className={hlRow('scheme-benefit')}
              onClick={() => playFromIndex(1)}
            />
            <InfoRow
              label={t.eligibility}
              text={scheme.eligibility}
              className={hlRow('scheme-eligibility')}
              onClick={() => playFromIndex(2)}
            />
            <InfoRow
              label={t.apply}
              text={scheme.apply}
              className={hlRow('scheme-apply')}
              onClick={() => playFromIndex(3)}
            />
          </section>

          <section className="flex flex-col gap-2">
            <h3 className="font-body text-label-lg text-light-on-surface inline-flex items-center gap-2">
              <FileText className="w-4 h-4 text-light-primary" aria-hidden="true" />
              {t.documents}
              <span className="font-body text-label-sm text-light-on-surface-variant">
                ({checked.filter(d => (scheme.documents || []).includes(d)).length}/{(scheme.documents || []).length} {t.ready})
              </span>
            </h3>
            <div className="grid sm:grid-cols-2 gap-2">
              {(scheme.documents || []).map(d => {
                const on = checked.includes(d)
                return (
                  <button
                    key={d}
                    type="button"
                    role="checkbox"
                    aria-checked={on}
                    onClick={() => toggleDoc(d)}
                    className={`min-h-[44px] flex items-center gap-2.5 px-3 py-2 rounded-md text-left font-body text-body-md border transition-colors ${
                      on
                        ? 'bg-light-secondary-container border-light-primary/40 text-light-on-surface'
                        : 'bg-light-surface-container-low border-light-outline-variant/40 text-light-on-surface'
                    }`}
                  >
                    {on ? (
                      <CheckSquare className="w-5 h-5 text-light-primary shrink-0" />
                    ) : (
                      <Square className="w-5 h-5 text-light-on-surface-variant shrink-0" />
                    )}
                    <span>{d}</span>
                  </button>
                )
              })}
            </div>
          </section>

          <section className="flex flex-col gap-2">
            <h3 className="font-body text-label-lg text-light-on-surface">{t.fields}</h3>
            <div className="flex flex-col gap-2">
              {(scheme.fields || []).map((f, i) => (
                <div
                  key={f.key}
                  className="rounded-md border border-light-outline-variant/40 bg-light-surface-container-low p-3 flex flex-col gap-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <label htmlFor={`scheme-${scheme.id}-${f.key}`} className="font-body text-label-lg text-light-on-surface">
                      {i + 1}. {f.label}
                    </label>
                    <button
                      type="button"
                      onClick={() => setOpenHelp(openHelp === f.key ? null : f.key)}
                      aria-expanded={openHelp === f.key}
                      className="min-w-[36px] min-h-[36px] rounded-full grid place-items-center text-light-primary hover:bg-light-surface-variant font-body text-label-lg"
                      aria-label={`${f.label} ?`}
                    >
                      ?
                    </button>
                  </div>
                  {f.sensitive ? (
                    <p className="inline-flex items-center gap-1.5 font-body text-label-sm text-light-on-surface-variant">
                      <Lock className="w-4 h-4 shrink-0" aria-hidden="true" />
                      {t.fillOnPortal}
                    </p>
                  ) : (
                    <input
                      id={`scheme-${scheme.id}-${f.key}`}
                      value={values[f.key] || ''}
                      onChange={e => setValues(v => ({ ...v, [f.key]: e.target.value }))}
                      className="min-h-[44px] px-3 rounded-md bg-light-surface-container-lowest border border-light-outline-variant font-body text-body-md text-light-on-surface"
                    />
                  )}
                  {f.value && !f.sensitive && (
                    <span className="font-body text-xs text-light-primary">{t.fromProfile}</span>
                  )}
                  {(openHelp === f.key || f.sensitive) && (
                    <p className="font-body text-body-md text-light-on-surface-variant">{f.help}</p>
                  )}
                </div>
              ))}
            </div>
          </section>

          <p className="rounded-md bg-light-tertiary-container text-light-on-tertiary-container px-3.5 py-2.5 font-body text-label-sm inline-flex items-start gap-2">
            <Lock className="w-4 h-4 shrink-0 mt-0.5" aria-hidden="true" />
            {t.privacy}
          </p>
        </div>

        <footer className="sticky bottom-0 bg-light-surface-container-lowest border-t border-light-outline-variant/40 px-4 sm:px-6 py-3 flex flex-wrap gap-2 justify-end">
          <button
            type="button"
            onClick={() => {
              handleClose()
              onAsk({ text: t.explainQ(scheme.name), source: 'voice_action', forceSpeak: true })
            }}
            className="inline-flex items-center gap-1.5 min-h-[44px] px-3.5 rounded-full bg-light-surface-container-low border border-light-outline-variant text-light-on-surface font-body text-label-sm sm:text-label-lg"
          >
            <MessageCircle className="w-4 h-4 text-light-primary" aria-hidden="true" />
            {t.explain}
          </button>
          <button
            type="button"
            onClick={() => {
              handleClose()
              onAsk({ text: t.fillQ(scheme.name), source: 'voice_action', forceSpeak: true })
            }}
            className="inline-flex items-center gap-1.5 min-h-[44px] px-3.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-label-sm sm:text-label-lg"
          >
            <Volume2 className="w-4 h-4" aria-hidden="true" />
            {t.askHelp}
          </button>
          <a
            href={scheme.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 min-h-[44px] px-4 rounded-full bg-light-primary text-light-on-primary font-body text-label-sm sm:text-label-lg"
          >
            {t.openPortal}
            <ExternalLink className="w-4 h-4" aria-hidden="true" />
          </a>
        </footer>
      </div>
    </div>
  )
}

function InfoRow({ label, text, className = '', onClick }) {
  return (
    <div onClick={onClick} className={`flex flex-col gap-0.5 cursor-pointer ${className}`}>
      <span className="font-body text-label-sm text-light-on-surface-variant">{label}</span>
      <span className="font-body text-body-md text-light-on-surface">{text}</span>
    </div>
  )
}

export default function SchemesCard({
  lang,
  profileKey,
  onAsk,
  onSpeakSegments,
  onStopAudio,
  activeSpeechKey,
  activeMessageId,
  voiceState,
}) {
  const t = SCHEME_COPY[lang] || SCHEME_COPY.en
  const [schemes, setSchemes] = useState(null)
  const [error, setError] = useState(false)
  const [expanded, setExpanded] = useState(false)
  const [active, setActive] = useState(null)

  useEffect(() => {
    const ctrl = new AbortController()
    setError(false)
    getSchemes(lang, ctrl.signal)
      .then(data => setSchemes(Array.isArray(data) ? data : []))
      .catch(() => {
        if (!ctrl.signal.aborted) setError(true)
      })
    return () => ctrl.abort()
  }, [lang, profileKey])

  const featured = schemes?.[0] || null
  const rest = schemes ? (expanded ? schemes.slice(1) : schemes.slice(1, 3)) : []
  const FeaturedIcon = featured ? SCHEME_ICONS[featured.icon] || Landmark : Landmark

  return (
    <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-md shadow-sm border border-light-outline-variant/30 flex flex-col gap-3">
      <header className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <Landmark className="w-5 h-5 text-light-primary shrink-0" aria-hidden="true" />
          <div className="min-w-0">
            <h2 className="font-body text-title-md sm:text-headline-md text-light-on-surface leading-snug">
              {t.title}
            </h2>
            <p className="font-body text-xs sm:text-label-sm text-light-on-surface-variant truncate">
              {t.sub}
            </p>
          </div>
        </div>
        {schemes && schemes.length > 3 && (
          <button
            type="button"
            onClick={() => setExpanded(v => !v)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-light-surface-container-low hover:bg-light-surface-variant text-light-primary font-body text-xs font-semibold shrink-0"
          >
            <span>{expanded ? t.showLess : t.showAll(schemes.length)}</span>
            <ChevronDown className={`w-3.5 h-3.5 transition-transform ${expanded ? 'rotate-180' : ''}`} />
          </button>
        )}
      </header>

      {error && <p className="font-body text-body-md text-light-on-surface-variant">{t.loadErr}</p>}

      {!schemes && !error && (
        <div className="flex flex-col gap-2" aria-hidden="true">
          <div className="h-24 rounded-md bg-light-surface-container-low animate-pulse" />
          <div className="h-12 rounded-md bg-light-surface-container-low animate-pulse" />
        </div>
      )}

      {/* #1 Top-Matched Spotlight Scheme — clicking card or buttons auto-starts speaking */}
      {featured && (
        <div
          onClick={() => setActive(featured)}
          className="rounded-md bg-light-surface-container-low hover:bg-light-surface-container border border-light-primary/20 p-3 flex flex-col gap-2 cursor-pointer transition-colors"
        >
          <div className="flex items-start gap-2.5">
            <span className="w-9 h-9 rounded-full bg-light-surface-container-lowest text-light-primary grid place-items-center shrink-0 shadow-xs">
              <FeaturedIcon className="w-4 h-4" aria-hidden="true" />
            </span>
            <div className="min-w-0 flex-1 flex flex-col gap-0.5">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="font-body text-label-lg text-light-on-surface">{featured.name}</span>
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-body text-xs">
                  <BadgeCheck className="w-3 h-3" aria-hidden="true" />
                  {featured.reason}
                </span>
              </div>
              <p className="font-body text-xs sm:text-label-sm font-normal text-light-on-surface-variant line-clamp-2">
                {featured.benefit}
              </p>
            </div>
          </div>

          <div
            className="flex flex-wrap items-center gap-2 pl-0 sm:pl-11"
            onClick={e => e.stopPropagation()}
          >
            <button
              type="button"
              onClick={() => onAsk({ text: t.explainQ(featured.name), source: 'voice_action', forceSpeak: true })}
              className="inline-flex items-center gap-1.5 min-h-9 px-3 rounded-full bg-light-surface-container-lowest hover:bg-light-surface-variant border border-light-outline-variant/60 text-light-primary font-body text-xs font-semibold transition-colors"
            >
              <Volume2 className="w-3.5 h-3.5" aria-hidden="true" />
              <span>{t.explain}</span>
            </button>
            <button
              type="button"
              onClick={() => setActive(featured)}
              className="inline-flex items-center gap-1.5 min-h-9 px-3.5 rounded-full bg-light-secondary-container hover:bg-light-surface-container-high text-light-on-secondary-container font-body text-xs font-semibold transition-colors"
            >
              <FileText className="w-3.5 h-3.5" aria-hidden="true" />
              <span>{t.fill}</span>
            </button>
          </div>
        </div>
      )}

      {/* Compact 1-Line Clickable Rows — clicking opens modal & auto-starts speaking */}
      {rest.length > 0 && (
        <div className="flex flex-col gap-2">
          {rest.map(s => {
            const Icon = SCHEME_ICONS[s.icon] || Landmark
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => setActive(s)}
                className="w-full min-h-12 text-left flex items-center justify-between gap-2.5 px-3 py-2.5 rounded-md bg-light-surface-container-low hover:bg-light-surface-variant transition-colors"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <span className="w-8 h-8 rounded-full bg-light-surface-container-lowest text-light-primary grid place-items-center shrink-0 shadow-xs">
                    <Icon className="w-4 h-4" aria-hidden="true" />
                  </span>
                  <div className="min-w-0">
                    <span className="block font-body text-label-sm sm:text-label-lg text-light-on-surface truncate">
                      {s.name}
                    </span>
                    <span className="block font-body text-xs text-light-on-surface-variant truncate">
                      {s.reason}
                    </span>
                  </div>
                </div>
                <ChevronRight className="w-4 h-4 text-light-primary shrink-0" aria-hidden="true" />
              </button>
            )
          })}
        </div>
      )}

      {active && (
        <FormHelper
          scheme={active}
          lang={lang}
          t={t}
          onClose={() => setActive(null)}
          onAsk={onAsk}
          autoSpeakOnOpen
          onSpeakSegments={onSpeakSegments}
          onStopAudio={onStopAudio}
          activeSpeechKey={activeSpeechKey}
          activeMessageId={activeMessageId}
          voiceState={voiceState}
        />
      )}
    </article>
  )
}
