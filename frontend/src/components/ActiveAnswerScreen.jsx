import { useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  BookOpen,
  Building2,
  Camera,
  ChevronDown,
  ChevronRight,
  CloudSun,
  ExternalLink,
  History,
  Keyboard,
  Loader2,
  MessageSquarePlus,
  Mic,
  Pause,
  Play,
  RotateCcw,
  Send,
  Share2,
  Sparkles,
  Sprout,
  Square,
  TrendingUp,
  User,
  Volume2,
  Wifi,
  WifiOff,
  X,
} from 'lucide-react'
import { ScreenLanguageSwitch } from './BrandHeader.jsx'
import { VOICE_LANGS } from './HomeScreen.jsx'
import CropDoctorCard, { buildAdvisoryShareText } from './CropDoctorCard.jsx'
import MandiMspCard from './MandiMspCard.jsx'
import { FormHelper, SchemeActionBanner } from './SchemesCard.jsx'
import WeatherSummaryCard from './WeatherSummaryCard.jsx'
import {
  LIVE_VOICE_COPY,
  PHOTO_DEFAULT_QUESTION,
  VOICE_LANG_NAMES,
  formatLocalDate,
  mapApiError,
} from '../locales/liveVoice.js'
import { getConversation } from '../services/api.js'
import { resizePlantPhoto } from '../utils/imageResize.js'

const COPY = {
  mr: {
    guest: 'अतिथी',
    slowBadge: 'आवाज वेग: हळू',
    threadTitle: 'सुरू असलेला संवाद',
    newQuestion: 'नवीन प्रश्न',
    modeGroupAria: 'संवाद पद्धत',
    attachPhotoAria: 'पिकाचा फोटो जोडा',
    removePhotoAria: 'फोटो काढा',
    attachedPhotoAlt: 'जोडलेला पिकाचा फोटो',
    photoReadyHint: 'फोटो निवडला — प्रश्न बोला किंवा तपासा दाबा',
    diagnoseBtn: 'फोटो तपासा',
    switchVoiceAria: 'आवाज मोडवर जा',
    historyTitle: 'मागील संवाद',
    historyEmpty: 'अजून कोणताही संवाद नाही.',
    followupPh: 'पुढचा प्रश्न लिहा...',
    send: 'पाठवा',
    photoErr: 'फोटो ४ MB पेक्षा लहान असावा.',
  },
  hi: {
    guest: 'अतिथि',
    slowBadge: 'आवाज गति: धीमी',
    threadTitle: 'चल रही बातचीत',
    newQuestion: 'नया सवाल',
    modeGroupAria: 'बातचीत का तरीका',
    attachPhotoAria: 'फसल की फोटो जोड़ें',
    removePhotoAria: 'फोटो हटाएं',
    attachedPhotoAlt: 'जुड़ी हुई फसल की फोटो',
    photoReadyHint: 'फोटो चुनी गई — सवाल बोलें या जांचें दबाएं',
    diagnoseBtn: 'फोटो जांचें',
    switchVoiceAria: 'आवाज मोड पर जाएं',
    historyTitle: 'पिछली बातचीत',
    historyEmpty: 'अभी कोई बातचीत नहीं है।',
    followupPh: 'अगला सवाल लिखें...',
    send: 'भेजें',
    photoErr: 'फोटो 4 MB से छोटी होनी चाहिए।',
  },
  en: {
    guest: 'Guest',
    slowBadge: 'Speech: Slow',
    threadTitle: 'Active Conversation',
    newQuestion: 'New Question',
    modeGroupAria: 'Conversation mode',
    attachPhotoAria: 'Attach plant photo',
    removePhotoAria: 'Remove photo',
    attachedPhotoAlt: 'Attached plant photo',
    photoReadyHint: 'Photo ready — speak or tap Diagnose',
    diagnoseBtn: 'Diagnose Photo',
    switchVoiceAria: 'Switch to voice mode',
    historyTitle: 'Recent Chats',
    historyEmpty: 'No chats yet.',
    followupPh: 'Type your follow-up...',
    send: 'Send',
    photoErr: 'Photo must be under 4 MB.',
  },
}

function salvageRawJsonHeadline(headline, existingSteps) {
  const trimmed = (headline || '').trim()
  if (!trimmed.startsWith('{') || !trimmed.includes('"headline"')) {
    return { headline, steps: existingSteps }
  }
  try {
    const parsed = JSON.parse(trimmed)
    if (parsed && typeof parsed.headline === 'string') {
      const pSteps = Array.isArray(parsed.steps) ? parsed.steps.filter(Boolean) : existingSteps
      return { headline: parsed.headline, steps: pSteps }
    }
  } catch {
    // Truncated JSON string fallback
  }
  const hm = trimmed.match(/"headline"\s*:\s*"((?:[^"\\]|\\.)*)"/)
  const cleanHead = hm ? hm[1].replace(/\\"/g, '"') : 'Detailed farming guidance'
  const salvagedSteps = [...existingSteps]
  if (!salvagedSteps.length) {
    const sm = trimmed.match(/"steps"\s*:\s*\[([\s\S]*)/)
    if (sm) {
      const part = sm[1].split(']')[0]
      for (const m of part.matchAll(/"((?:[^"\\]|\\.)*)"/g)) {
        const s = m[1].replace(/\\"/g, '"').trim()
        if (s) salvagedSteps.push(s)
      }
    }
  }
  return { headline: cleanHead, steps: salvagedSteps }
}

export function normalizeAnswerForView(raw) {
  if (!raw) return null
  const rawSteps = Array.isArray(raw.steps) ? raw.steps.filter(Boolean) : []
  const sources = Array.isArray(raw.sources) ? raw.sources : []
  const rawHeadline = raw.headline || raw.display_answer || raw.spoken_answer || ''
  const { headline, steps } = salvageRawJsonHeadline(rawHeadline, rawSteps)
  const explanation = typeof raw.explanation === 'string' && raw.explanation.trim() ? raw.explanation.trim() : null
  const kind = raw.kind || (!steps.length && !sources.length ? 'answer' : 'advice')
  const context_note = raw.context_note || raw.weather_tip || null
  const question = raw.question || null

  const hadRawJsonSpeech =
    Array.isArray(raw.speech) &&
    raw.speech.some(s => typeof s?.text === 'string' && s.text.trim().startsWith('{'))

  let speech = Array.isArray(raw.speech) && !hadRawJsonSpeech ? raw.speech : []
  if (!speech.length) {
    speech = []
    if (headline) speech.push({ key: 'headline', text: headline })
    if (explanation) speech.push({ key: 'explanation', text: explanation })
    steps.forEach((s, i) => speech.push({ key: `step-${i}`, text: s }))
    if (context_note) speech.push({ key: 'context', text: context_note })
    if (question) speech.push({ key: 'question', text: question })
  }
  return {
    ...raw,
    kind,
    headline,
    explanation,
    steps,
    context_note,
    question,
    sources,
    follow_ups: Array.isArray(raw.follow_ups) ? raw.follow_ups : [],
    tool_errors: Array.isArray(raw.tool_errors) ? raw.tool_errors : [],
    mode: raw.mode || 'normal',
    speech,
  }
}

function normWs(s) {
  return (s || '').replace(/\s+/g, ' ').trim()
}

function SourcesDetails({ sources, uiLang, ac }) {
  if (!sources || !sources.length) return null
  return (
    <details
      onToggle={e => {
        if (e.currentTarget.open) {
          e.currentTarget.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
        }
      }}
      className="rounded-md bg-light-surface-variant/45 px-3.5 py-2 text-light-on-surface-variant group"
    >
      <summary className="list-none cursor-pointer min-h-[40px] flex items-center justify-between gap-2 font-body text-label-sm text-light-primary">
        <span className="inline-flex items-center gap-1.5">
          <BookOpen className="w-4 h-4 shrink-0" aria-hidden="true" />
          <span>{ac.sourcesCount(sources.length)}</span>
        </span>
        <ChevronDown className="w-4 h-4 shrink-0 transition-transform group-open:rotate-180" aria-hidden="true" />
      </summary>
      <ul className="mt-2 pt-2 border-t border-light-outline-variant/40 flex flex-col gap-2">
        {sources.map((src, i) => (
          <li key={i} className="font-body text-body-md flex flex-wrap items-center gap-2">
            {src.url ? (
              <a
                href={src.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-light-primary underline py-1"
              >
                <span className="line-clamp-1">{src.title || src.url}</span>
                <ExternalLink className="w-3.5 h-3.5 shrink-0" />
              </a>
            ) : (
              <span>{src.title}</span>
            )}
            {src.domain && (
              <span className="font-mono text-mono-sm text-light-on-surface-variant">
                {src.domain}
              </span>
            )}
            {src.date && (
              <span className="font-body text-label-sm text-light-on-surface-variant">
                {formatLocalDate(src.date, uiLang)}
              </span>
            )}
            {src.official === true && (
              <span className="px-2 py-0.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-sm">
                {ac.official}
              </span>
            )}
          </li>
        ))}
      </ul>
    </details>
  )
}

function AdviceCard({
  rawAnswer,
  fallbackImageUrl = null,
  uiLang,
  district,
  ac,
  isPlayingThis,
  isAudioPaused,
  activeSpeechKey,
  isDebug,
  onPlayAnswer,
  onPauseAudio,
  onStopAudio,
  onFollowUp,
  onTellMeMore,
  onOpenSchemeForm,
}) {
  const answer = normalizeAnswerForView(rawAnswer)
  const cardRef = useRef(null)
  const [kvkOpen, setKvkOpen] = useState(false)
  const [mismatch, setMismatch] = useState(false)

  useEffect(() => {
    if (!isPlayingThis || !activeSpeechKey || !cardRef.current) return
    const el = cardRef.current.querySelector(`[data-speech-key="${activeSpeechKey}"]`)
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [isPlayingThis, activeSpeechKey])

  useEffect(() => {
    if (!isDebug || !cardRef.current || !answer) return
    const segMap = Object.fromEntries(answer.speech.map(s => [s.key, normWs(s.text)]))
    const nodes = cardRef.current.querySelectorAll('[data-speech-key]')
    let bad = false
    nodes.forEach(node => {
      const k = node.getAttribute('data-speech-key')
      const domTxt = normWs(node.textContent)
      if (segMap[k] !== undefined && domTxt !== segMap[k]) {
        bad = true
        console.warn('[SpeechGuard] Mismatch on', k, { domTxt, speechTxt: segMap[k] })
      }
    })
    setMismatch(bad)
  }, [isDebug, rawAnswer, answer])

  if (!answer) return null

  const segIndexFor = key => Math.max(0, answer.speech.findIndex(s => s.key === key))
  const hlClass = key =>
    isPlayingThis && activeSpeechKey === key
      ? 'bg-light-secondary-container/75 rounded-md px-1.5 py-0.5 transition-colors motion-reduce:transition-none'
      : 'transition-colors motion-reduce:transition-none'

  // 1. Plain assistant bubble for small-talk `chat`
  if (answer.kind === 'chat') {
    return (
      <div ref={cardRef} className="flex items-start gap-2.5 max-w-xl" aria-live="polite">
        <span className="w-8 h-8 rounded-full bg-light-primary text-light-on-primary flex items-center justify-center shrink-0 mt-0.5">
          <Sprout className="w-4 h-4" aria-hidden="true" />
        </span>
        <div className="bg-light-surface-container-low rounded-xl px-4 py-3 flex items-center gap-2.5 border border-light-outline-variant/30">
          <p
            data-speech-key="headline"
            onClick={() => onPlayAnswer(answer, segIndexFor('headline'))}
            className={`font-body text-body-md text-light-on-surface text-pretty cursor-pointer ${hlClass('headline')}`}
          >
            {answer.headline}
          </p>
          <button
            type="button"
            aria-label={isPlayingThis ? ac.stop : ac.listen}
            onClick={() => (isPlayingThis ? onStopAudio() : onPlayAnswer(answer, 0))}
            className="min-w-[40px] min-h-[40px] grid place-items-center rounded-full bg-light-surface-container-lowest text-light-primary border border-light-outline-variant/40 shrink-0"
          >
            {isPlayingThis ? <Square className="w-4 h-4 fill-current" /> : <Volume2 className="w-4 h-4" />}
          </button>
        </div>
      </div>
    )
  }

  const isPriceCtx = /भाव|रुपये|क्विंटल|mandi|price|market/i.test(answer.context_note || '')
  const showTellMore =
    answer.mode === 'normal' && ['advice', 'answer', 'clarify'].includes(answer.kind)
  const doctorImageUrl = answer.image_url || fallbackImageUrl || null
  const hasPhotoDiagnosis = Boolean(answer.observation || doctorImageUrl)
  const shareText = buildAdvisoryShareText(answer, answer.observation, uiLang)
  const whatsappHref = `https://wa.me/?text=${encodeURIComponent(shareText)}`
  const showActionsRow = showTellMore || answer.follow_ups.length > 0 || hasPhotoDiagnosis || answer.steps.length > 0
  const toolNoticeNames = answer.tool_errors.map(k => ac.toolDataNames[k] || k).join(', ')
  const activelySpeaking = isPlayingThis && !isAudioPaused

  return (
    <article
      ref={cardRef}
      aria-live="polite"
      className="bg-light-surface-container-low rounded-xl p-3.5 sm:p-gutter-md flex flex-col gap-3 border border-light-outline-variant/30"
    >
      {/* Audio bar: clear Listen/Playing, Pause/Resume, Stop states */}
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-light-outline-variant/40">
        <div className="flex items-center gap-2">
          <span className="w-7 h-7 sm:w-8 sm:h-8 rounded-full bg-light-primary text-light-on-primary flex items-center justify-center shrink-0">
            <Sprout className="w-4 h-4" aria-hidden="true" />
          </span>
          {isDebug && mismatch && (
            <span className="px-2 py-0.5 rounded-full bg-light-error text-light-on-error font-mono text-mono-sm">
              {ac.debugMismatch}
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label={ac.listen}>
          {!isPlayingThis ? (
            <button
              type="button"
              onClick={() => onPlayAnswer(answer, 0)}
              className="inline-flex items-center gap-1.5 min-h-[38px] sm:min-h-[42px] px-3 sm:px-3.5 rounded-full bg-light-secondary-container text-light-on-secondary-container hover:bg-light-surface-container-high font-body text-xs sm:text-label-sm transition-colors"
            >
              <Play className="w-3.5 h-3.5 fill-current" aria-hidden="true" />
              <span>{ac.listen}</span>
            </button>
          ) : (
            <>
              <button
                type="button"
                aria-pressed={isAudioPaused}
                aria-label={isAudioPaused ? ac.resume || ac.listen : ac.pause}
                onClick={onPauseAudio}
                className={`inline-flex items-center gap-1.5 min-h-[38px] sm:min-h-[42px] px-3 sm:px-3.5 rounded-full border border-light-outline-variant/50 font-body text-xs sm:text-label-sm transition-colors ${
                  isAudioPaused
                    ? 'bg-light-primary text-light-on-primary shadow-xs'
                    : 'bg-light-surface-container-lowest text-light-on-surface hover:bg-light-surface-container'
                }`}
              >
                {isAudioPaused ? (
                  <>
                    <Play className="w-3.5 h-3.5 fill-current" aria-hidden="true" />
                    <span>{ac.resume || ac.listen}</span>
                  </>
                ) : (
                  <>
                    <Pause className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>{ac.pause}</span>
                  </>
                )}
              </button>

              <button
                type="button"
                aria-label={ac.stop}
                onClick={onStopAudio}
                className="inline-flex items-center gap-1 min-h-[38px] sm:min-h-[42px] px-3 rounded-full bg-light-surface-container-lowest text-light-error border border-light-outline-variant/50 hover:bg-light-error-container font-body text-xs sm:text-label-sm"
              >
                <Square className="w-3.5 h-3.5 fill-current" aria-hidden="true" />
                <span>{ac.stop}</span>
              </button>
            </>
          )}
        </div>
      </div>

      {/* 0. Visual Crop Doctor Diagnosis Card (when a plant photo was analyzed) */}
      {hasPhotoDiagnosis && (
        <CropDoctorCard
          observation={answer.observation}
          imageUrl={doctorImageUrl}
          lang={uiLang}
        />
      )}

      {/* 0b. Agmarknet Mandi vs Official MSP Comparison Card */}
      {answer.mandi_insight && (
        <MandiMspCard insight={answer.mandi_insight} lang={uiLang} />
      )}

      {/* 0c. Verified Government Scheme Action Banner (matches spoken scheme facts) */}
      {answer.scheme_card && (
        <SchemeActionBanner
          scheme={answer.scheme_card}
          lang={uiLang}
          onOpenForm={sc => onOpenSchemeForm?.(sc, true)}
        />
      )}

      {/* 1. Headline */}
      <h2
        data-speech-key="headline"
        onClick={() => onPlayAnswer(answer, segIndexFor('headline'))}
        className={`font-body text-body-lg font-semibold text-light-on-surface text-pretty cursor-pointer ${hlClass('headline')}`}
      >
        {answer.headline}
      </h2>

      {/* 1b. Detailed Explanation Paragraph */}
      {answer.explanation && (
        <p
          data-speech-key="explanation"
          onClick={() => onPlayAnswer(answer, segIndexFor('explanation'))}
          className={`font-body text-body-md text-light-on-surface/90 leading-relaxed text-pretty cursor-pointer ${hlClass('explanation')}`}
        >
          {answer.explanation}
        </p>
      )}

      {/* 2. Steps (<ol> with numbered badges) */}
      {answer.steps.length > 0 && (
        <ol className="flex flex-col gap-2 bg-light-surface-container-lowest rounded-md p-3 sm:p-3.5">
          {answer.steps.map((step, i) => {
            const key = `step-${i}`
            return (
              <li
                key={key}
                onClick={() => onPlayAnswer(answer, segIndexFor(key))}
                className={`flex items-start gap-2.5 cursor-pointer ${hlClass(key)}`}
              >
                <span
                  aria-hidden="true"
                  className="w-6 h-6 rounded-full bg-light-primary text-light-on-primary font-mono text-mono-sm grid place-items-center shrink-0 mt-0.5"
                >
                  {i + 1}
                </span>
                <span data-speech-key={key} className="font-body text-body-md text-light-on-surface text-pretty">
                  {step}
                </span>
              </li>
            )
          })}
        </ol>
      )}

      {/* 3. Context note chip */}
      {answer.context_note && (
        <div
          onClick={() => onPlayAnswer(answer, segIndexFor('context'))}
          className={`bg-light-surface-variant/65 rounded-md p-3 flex items-start gap-2.5 cursor-pointer ${hlClass('context')}`}
        >
          {isPriceCtx ? (
            <TrendingUp className="w-5 h-5 text-light-secondary shrink-0 mt-0.5" aria-hidden="true" />
          ) : (
            <CloudSun className="w-5 h-5 text-light-primary shrink-0 mt-0.5" aria-hidden="true" />
          )}
          <span data-speech-key="context" className="font-body text-body-md text-light-on-surface">
            {answer.context_note}
          </span>
        </div>
      )}

      {/* 4. Clarifying question block */}
      {answer.question && (
        <div
          onClick={() => onPlayAnswer(answer, segIndexFor('question'))}
          className={`bg-light-secondary-container/60 border border-light-outline-variant/40 rounded-md p-3.5 flex flex-col gap-1 cursor-pointer ${hlClass('question')}`}
        >
          <p data-speech-key="question" className="font-body text-body-lg text-light-on-surface font-semibold">
            {answer.question}
          </p>
          <span className="font-body text-label-sm text-light-on-surface-variant">
            {ac.answerByVoiceOrType}
          </span>
        </div>
      )}

      {/* 5. Actions row ("Tell me more" + up to 3 follow-up chips) */}
      {showActionsRow && (
        <div className="flex flex-wrap items-center gap-2 pt-1">
          {showTellMore && (
            <button
              type="button"
              onClick={onTellMeMore}
              className="inline-flex items-center gap-1.5 min-h-[40px] sm:min-h-[44px] px-3.5 sm:px-4 rounded-full bg-light-primary text-light-on-primary hover:bg-light-primary-container font-body text-label-sm"
            >
              <Sparkles className="w-4 h-4" aria-hidden="true" />
              <span>{ac.tellMeMore}</span>
            </button>
          )}
          {answer.follow_ups.slice(0, 3).map((chip, i) => (
            <button
              key={i}
              type="button"
              onClick={() => onFollowUp(chip)}
              className="inline-flex items-center min-h-[40px] sm:min-h-[44px] px-3.5 sm:px-4 rounded-full bg-light-surface-container-lowest text-light-primary border border-light-outline-variant/50 hover:bg-light-surface-variant font-body text-label-sm transition-colors"
            >
              {chip}
            </button>
          ))}

          {(hasPhotoDiagnosis || answer.steps.length > 0) && ac.shareWhatsapp && (
            <a
              href={whatsappHref}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 min-h-[40px] sm:min-h-[44px] px-3.5 sm:px-4 rounded-full bg-light-surface-container-lowest text-light-primary border border-light-primary/35 hover:bg-light-surface-variant font-body text-label-sm transition-colors"
            >
              <Share2 className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span>{ac.shareWhatsapp}</span>
            </a>
          )}
        </div>
      )}

      {/* 6. Calm needs_expert button + expandable KVK info */}
      {answer.needs_expert && (
        <div className="flex flex-col gap-2">
          <button
            type="button"
            aria-expanded={kvkOpen}
            onClick={() => setKvkOpen(v => !v)}
            className="inline-flex items-center justify-between gap-2 min-h-[44px] px-4 py-2 rounded-md bg-light-tertiary-container text-light-on-tertiary-container font-body text-label-lg text-left"
          >
            <span className="inline-flex items-center gap-2">
              <Building2 className="w-5 h-5 shrink-0" aria-hidden="true" />
              <span>{ac.contactKvk}</span>
            </span>
            <ChevronDown className={`w-4 h-4 shrink-0 transition-transform ${kvkOpen ? 'rotate-180' : ''}`} />
          </button>
          {kvkOpen && (
            <div className="rounded-md bg-light-surface-container-lowest border border-light-outline-variant/40 p-3.5 flex flex-col gap-2">
              <span className="font-body text-label-lg text-light-on-surface">{ac.kvkPanelTitle}</span>
              <p className="font-body text-body-md text-light-on-surface-variant">
                {ac.kvkPanelDesc(district)}
              </p>
              <a
                href={`https://www.google.com/search?q=${encodeURIComponent(`Krishi Vigyan Kendra ${district || ''}`)}`}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 min-h-[40px] text-light-primary underline font-body text-label-sm w-fit"
              >
                <span>{ac.kvkSearchBtn}</span>
                <ExternalLink className="w-4 h-4" />
              </a>
            </div>
          )}
        </div>
      )}

      {/* 7. Collapsed Sources (<details>) */}
      <SourcesDetails sources={answer.sources} uiLang={uiLang} ac={ac} />

      {/* 8. Amber tool error notice ONLY when tool_errors is non-empty */}
      {answer.tool_errors.length > 0 && (
        <div className="rounded-md bg-light-secondary-container text-light-on-secondary-container px-3.5 py-2.5 flex items-center gap-2 font-body text-label-sm">
          <AlertTriangle className="w-4 h-4 shrink-0" aria-hidden="true" />
          <span>
            {ac.toolNoticePrefix} {toolNoticeNames}
          </span>
        </div>
      )}
    </article>
  )
}

export default function ActiveAnswerScreen({
  lang,
  onLangChange,
  voiceLang,
  onVoiceLangChange,
  continuousListening,
  user,
  dashboard,
  dashboardLoading = false,
  conversations = [],
  onToggleReminder,
  messages,
  streamingTool,
  isStreaming,
  errorBanner,
  onNewQuestion,
  onSendFollowUp,
  onTellMeMore,
  onSelectConversation,
  onOpenProfile,
  onPlayAnswer,
  onSpeakSegments,
  onPauseAudio,
  onStopAudio,
  activeSpeechKey,
  activeMessageId,
  isAudioPaused,
  voiceState,
  voiceErrorCode,
  elapsedSeconds,
  level,
  debugStats,
  isDebug,
  onPrimaryVoiceTap,
  onNotRightSayAgain,
  chatMode,
  onChatModeChange,
  pendingPhoto = null,
  onPhotoSelect,
  onPhotoClear,
}) {
  const t = COPY[lang] || COPY.en
  const lv = LIVE_VOICE_COPY[lang] || LIVE_VOICE_COPY.en
  const [online, setOnline] = useState(navigator.onLine)
  const [followText, setFollowText] = useState('')
  const [localPhotoFile, setLocalPhotoFile] = useState(null)
  const [localPhotoUrl, setLocalPhotoUrl] = useState('')
  const [photoError, setPhotoError] = useState('')
  const [activeSchemeModal, setActiveSchemeModal] = useState(null) // { scheme, autoSpeak }
  const autoOpenedMsgIdsRef = useRef(new Set())
  const photoFile = pendingPhoto ? pendingPhoto.file : localPhotoFile
  const photoUrl = pendingPhoto ? pendingPhoto.url : localPhotoUrl
  const fileInputRef = useRef(null)
  const bottomRef = useRef(null)

  useEffect(() => {
    const onUp = () => setOnline(true)
    const onDown = () => setOnline(false)
    window.addEventListener('online', onUp)
    window.addEventListener('offline', onDown)
    return () => {
      window.removeEventListener('online', onUp)
      window.removeEventListener('offline', onDown)
    }
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [messages.length, streamingTool])

  // Auto-open pre-filled FormHelper when user asks by voice/text to "open <scheme>" or "fill <scheme> form"
  useEffect(() => {
    const last = messages[messages.length - 1]
    const sc = last?.role === 'assistant' ? last?.answer?.scheme_card : null
    if (!sc?.auto_open_form) return
    const msgKey = last?.answer?.message_id || `idx-${messages.length - 1}`
    if (autoOpenedMsgIdsRef.current.has(msgKey)) return
    autoOpenedMsgIdsRef.current.add(msgKey)
    setActiveSchemeModal({ scheme: sc, autoSpeak: false })
  }, [messages])

  useEffect(() => {
    return () => {
      if (localPhotoUrl) URL.revokeObjectURL(localPhotoUrl)
    }
  }, [localPhotoUrl])

  async function handlePhotoPick(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setPhotoError('')
    try {
      const resized = await resizePlantPhoto(file)
      if (onPhotoSelect) {
        onPhotoSelect(resized)
      } else {
        if (localPhotoUrl) URL.revokeObjectURL(localPhotoUrl)
        setLocalPhotoFile(resized)
        setLocalPhotoUrl(URL.createObjectURL(resized))
      }
    } catch {
      setPhotoError(t.photoErr)
    }
  }

  function clearPhoto() {
    if (onPhotoClear) {
      onPhotoClear()
    } else {
      if (localPhotoUrl) URL.revokeObjectURL(localPhotoUrl)
      setLocalPhotoFile(null)
      setLocalPhotoUrl('')
    }
    setPhotoError('')
  }

  function handleSubmit(forcedSource = null) {
    const clean = followText.trim()
    if (!clean && !photoFile) return
    const fallbackPhotoQ = PHOTO_DEFAULT_QUESTION[voiceLang] || PHOTO_DEFAULT_QUESTION.en
    const src = forcedSource || (chatMode === 'voice' && !clean ? 'voice_action' : 'type')
    onSendFollowUp({ text: clean || fallbackPhotoQ, image: photoFile, source: src })
    setFollowText('')
    clearPhoto()
  }

  async function openHistoryChat(id) {
    try {
      const rows = await getConversation(id)
      onSelectConversation(rows, id)
    } catch {
      // ignore
    }
  }

  const lastUserIdx = messages.reduce((acc, m, i) => (m.role === 'user' ? i : acc), -1)
  const stateMeta = lv.states[voiceState] || lv.states.idle
  const orbActive = ['listening', 'hearing', 'transcribing', 'thinking', 'speaking'].includes(voiceState)
  const voiceLangDisplay = VOICE_LANG_NAMES[voiceLang]?.[lang] || voiceLang
  const hintLine = continuousListening ? lv.hintVoice(voiceLangDisplay) : lv.hintPtt(voiceLangDisplay)
  const mm = String(Math.floor(elapsedSeconds / 60)).padStart(2, '0')
  const ss = String(elapsedSeconds % 60).padStart(2, '0')
  const toolLabel = streamingTool ? lv.tools[streamingTool] || lv.tools.writing : ''
  const voiceErrorMsg = voiceErrorCode ? mapApiError({ code: voiceErrorCode }, lang) : ''
  const isSlowSpeech = Boolean(user?.profile?.slow_speech)
  const displayName = user?.is_guest ? t.guest : user?.name || t.guest
  const canSendFollow = Boolean((followText.trim() || photoFile) && !isStreaming)

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      {/* Compact single-row header on mobile; full metadata on md+ */}
      <header className="w-full bg-light-surface-container-lowest border-b border-light-outline-variant/40 sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-3 sm:px-gutter-md md:px-page-margin py-2 sm:py-3 flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={onNewQuestion}
            className="flex items-center gap-2 sm:gap-3 text-left min-h-[42px] min-w-0"
          >
            <span className="w-9 h-9 sm:w-11 sm:h-11 rounded-md bg-light-primary text-light-on-primary grid place-items-center shadow-sm shrink-0">
              <Sprout className="w-5 h-5 sm:w-6 sm:h-6" aria-hidden="true" />
            </span>
            <div className="flex flex-col min-w-0">
              <span className="font-body text-base sm:text-headline-md font-bold text-light-on-surface leading-tight whitespace-nowrap">
                {lang === 'en' ? 'Kisan Mitra' : 'किसान मित्र'}
              </span>
              <span className="hidden sm:block font-mono text-mono-sm text-light-on-surface-variant tracking-wider">
                {lang === 'en' ? 'FARMING ASSISTANT' : 'KISAN MITRA'}
              </span>
            </div>
          </button>

          <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
            <div
              className={`hidden xl:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full ${
                online
                  ? 'bg-light-surface-variant text-light-primary'
                  : 'bg-light-error-container text-light-on-error-container'
              }`}
            >
              {online ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
              <span className="font-body text-label-sm">
                {online ? lv.health.netOnline : lv.health.netOffline}
              </span>
            </div>

            {isSlowSpeech && (
              <div className="hidden lg:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-light-secondary-container text-light-on-secondary-container">
                <Volume2 className="w-4 h-4" aria-hidden="true" />
                <span className="font-body text-label-sm">{t.slowBadge}</span>
              </div>
            )}

            <label
              htmlFor="chat-header-voice-lang"
              className="hidden md:inline-flex items-center gap-1.5"
              title={lv.voiceLangCaption}
            >
              <span className="font-body text-label-sm text-light-on-surface-variant">
                {lv.voiceLangCaption}:
              </span>
              <select
                id="chat-header-voice-lang"
                name="header_voice_language"
                aria-label={lv.voiceLangCaption}
                value={voiceLang}
                onChange={e => onVoiceLangChange(e.target.value)}
                className="min-h-[40px] pl-3 rounded-full bg-light-surface-container-low border border-light-outline-variant font-body text-label-sm text-light-on-surface"
              >
                {VOICE_LANGS.map(v => (
                  <option key={v.code} value={v.code}>
                    {v.label}
                  </option>
                ))}
              </select>
            </label>

            <ScreenLanguageSwitch lang={lang} onChange={onLangChange} compact />

            <button
              type="button"
              onClick={onOpenProfile}
              aria-label={displayName}
              className="inline-flex items-center gap-2 min-h-10 sm:min-h-11 px-1.5 sm:pl-2 sm:pr-3.5 rounded-full bg-light-surface-container-low hover:bg-light-surface-variant text-light-on-surface border border-light-outline-variant/40"
            >
              <span className="w-7 h-7 sm:w-8 sm:h-8 rounded-full bg-light-primary text-light-on-primary grid place-items-center shrink-0">
                <User className="w-4 h-4" />
              </span>
              <span className="hidden sm:inline font-body text-label-sm truncate max-w-[115px]">
                {displayName}
              </span>
            </button>
          </div>
        </div>
      </header>

      {/* Natural document scroll on mobile (<lg); two-pane sticky layout on desktop (lg+) */}
      <main className="flex-1 w-full max-w-7xl mx-auto px-3 sm:px-gutter-md md:px-page-margin py-3 sm:py-gutter-lg">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-gutter-lg items-start">
          {/* Left 7 Columns: Active Thread + Live Voice / Type Dock */}
          <section className="lg:col-span-7 flex flex-col gap-3 sm:gap-gutter-md lg:sticky lg:top-[84px]">
            <article className="bg-light-surface-container-lowest rounded-xl p-3 sm:p-gutter-md shadow-sm border border-light-outline-variant/30 flex flex-col gap-3 sm:gap-gutter-md lg:h-[calc(100vh-116px)]">
              <header className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-light-outline-variant/40 shrink-0">
                <h1 className="font-body text-title-md sm:text-headline-md text-light-on-surface">
                  {t.threadTitle}
                </h1>

                <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
                  <div
                    role="group"
                    aria-label={t.modeGroupAria}
                    className="inline-flex items-center p-0.5 sm:p-1 rounded-full bg-light-surface-container-low border border-light-outline-variant/40"
                  >
                    <button
                      type="button"
                      aria-pressed={chatMode === 'voice'}
                      onClick={() => onChatModeChange('voice')}
                      className={`inline-flex items-center gap-1.5 min-h-[36px] sm:min-h-[40px] px-3 rounded-full font-body text-xs sm:text-label-sm transition-colors ${
                        chatMode === 'voice'
                          ? 'bg-light-primary text-light-on-primary'
                          : 'text-light-on-surface-variant hover:text-light-on-surface'
                      }`}
                    >
                      <Mic className="w-3.5 h-3.5 sm:w-4 sm:h-4" aria-hidden="true" />
                      <span>{lv.modeVoice}</span>
                    </button>
                    <button
                      type="button"
                      aria-pressed={chatMode === 'type'}
                      onClick={() => onChatModeChange('type')}
                      className={`inline-flex items-center gap-1.5 min-h-[36px] sm:min-h-[40px] px-3 rounded-full font-body text-xs sm:text-label-sm transition-colors ${
                        chatMode === 'type'
                          ? 'bg-light-primary text-light-on-primary'
                          : 'text-light-on-surface-variant hover:text-light-on-surface'
                      }`}
                    >
                      <Keyboard className="w-3.5 h-3.5 sm:w-4 sm:h-4" aria-hidden="true" />
                      <span>{lv.modeType}</span>
                    </button>
                  </div>

                  <button
                    type="button"
                    onClick={onNewQuestion}
                    className="inline-flex items-center gap-1.5 min-h-[36px] sm:min-h-[40px] px-3 sm:px-3.5 rounded-full bg-light-surface-container-low text-light-on-surface hover:bg-light-surface-container font-body text-xs sm:text-label-sm"
                  >
                    <MessageSquarePlus className="w-4 h-4 text-light-primary shrink-0" />
                    <span>{t.newQuestion}</span>
                  </button>
                </div>
              </header>

              {/* Conversation timeline: natural flow on mobile, scrollable pane on desktop */}
              <div className="lg:flex-1 lg:overflow-y-auto lg:pr-1 flex flex-col gap-3.5 sm:gap-4">
                {messages.map((msg, idx) =>
                  msg.role === 'user' ? (
                    <div key={idx} className="flex flex-col items-end gap-1">
                      <div className="max-w-xl bg-light-surface-variant rounded-xl px-4 py-2.5 sm:py-3 flex flex-col gap-2">
                        <span className="font-body text-xs sm:text-label-sm text-light-primary">
                          {displayName}
                        </span>
                        {msg.imageUrl && (
                          <img
                            src={msg.imageUrl}
                            alt={t.attachedPhotoAlt}
                            className="max-h-44 w-auto rounded-lg object-cover border border-light-outline-variant/60 self-start"
                          />
                        )}
                        <p className="font-body text-body-md text-light-on-surface text-pretty">
                          {msg.text}
                        </p>
                      </div>
                      {idx === lastUserIdx && msg.viaVoice && (
                        <button
                          type="button"
                          onClick={onNotRightSayAgain}
                          className="inline-flex items-center gap-1 min-h-[36px] px-3 rounded-full text-light-primary hover:bg-light-surface-container-low font-body text-xs sm:text-label-sm"
                        >
                          <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
                          <span>{lv.notRightSayAgain}</span>
                        </button>
                      )}
                    </div>
                  ) : (
                    <AdviceCard
                      key={idx}
                      rawAnswer={msg.answer}
                      fallbackImageUrl={
                        messages[idx - 1]?.role === 'user' ? messages[idx - 1].imageUrl : null
                      }
                      uiLang={lang}
                      district={user?.profile?.district}
                      ac={lv.answerCard}
                      isPlayingThis={
                        voiceState === 'speaking' &&
                        activeMessageId === (msg.answer?.message_id ?? idx)
                      }
                      isAudioPaused={isAudioPaused}
                      activeSpeechKey={activeSpeechKey}
                      isDebug={isDebug}
                      onPlayAnswer={(ans, startIdx = 0) =>
                        onPlayAnswer(ans, startIdx, msg.answer?.message_id ?? idx)
                      }
                      onPauseAudio={onPauseAudio}
                      onStopAudio={onStopAudio}
                      onFollowUp={q =>
                        onSendFollowUp({
                          text: q,
                          source: chatMode === 'voice' ? 'voice_action' : 'type',
                        })
                      }
                      onTellMeMore={() => onTellMeMore(idx)}
                      onOpenSchemeForm={(sc, shouldSpeak = true) =>
                        setActiveSchemeModal({ scheme: sc, autoSpeak: shouldSpeak })
                      }
                    />
                  ),
                )}

                {isStreaming && (
                  <div className="flex items-center gap-2.5 px-4 py-3 rounded-xl bg-light-secondary-container text-light-on-secondary-container">
                    <Loader2 className="w-5 h-5 animate-spin shrink-0" aria-hidden="true" />
                    <span className="font-body text-label-lg">{toolLabel}</span>
                  </div>
                )}

                {errorBanner && (
                  <div
                    role="alert"
                    className="rounded-xl bg-light-error-container text-light-on-error-container px-4 py-3 font-body text-body-md"
                  >
                    {errorBanner}
                  </div>
                )}

                {voiceErrorMsg && (
                  <div
                    role="alert"
                    className="rounded-xl bg-light-secondary-container text-light-on-secondary-container px-4 py-3 font-body text-body-md"
                  >
                    {voiceErrorMsg}
                  </div>
                )}
                <div ref={bottomRef} />
              </div>

              {photoUrl && (
                <div className="flex flex-wrap items-center justify-between gap-2.5 p-2.5 rounded-lg bg-light-surface-container-low border border-light-primary/35 shrink-0">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <img
                      src={photoUrl}
                      alt={t.attachedPhotoAlt}
                      className="w-12 h-12 rounded-md object-cover border border-light-outline-variant shrink-0"
                    />
                    <span className="font-body text-xs sm:text-label-sm text-light-on-surface">
                      {t.photoReadyHint}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 ml-auto">
                    <button
                      type="button"
                      disabled={isStreaming}
                      onClick={() => handleSubmit(chatMode === 'voice' ? 'voice_action' : 'type')}
                      className="inline-flex items-center gap-1.5 min-h-[40px] px-3.5 rounded-full bg-light-primary text-light-on-primary shadow-xs hover:bg-light-primary-container disabled:opacity-45 font-body text-label-sm font-semibold"
                    >
                      <Send className="w-3.5 h-3.5" aria-hidden="true" />
                      <span>{t.diagnoseBtn}</span>
                    </button>
                    <button
                      type="button"
                      aria-label={t.removePhotoAria}
                      onClick={clearPhoto}
                      className="min-w-[40px] min-h-[40px] grid place-items-center rounded-full bg-light-surface-container-lowest border border-light-outline-variant"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              )}

              {photoError && (
                <p role="alert" className="font-body text-body-md text-light-error shrink-0">
                  {photoError}
                </p>
              )}

              {/* Compact sticky bottom dock */}
              <footer className="pt-2 border-t border-light-outline-variant/30 sticky bottom-0 bg-light-surface-container-lowest z-10 shrink-0">
                <input
                  id="chat-plant-photo"
                  name="chat_plant_photo"
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={handlePhotoPick}
                />

                {chatMode === 'voice' ? (
                  <div className="bg-light-surface-container-low rounded-xl p-2.5 sm:p-3.5 border border-light-outline-variant/40 flex items-center justify-between gap-2.5 sm:gap-4">
                    <div className="flex items-center gap-3 min-w-0 flex-1">
                      {/* Clean circular orb button — icon centered, zero pill text overflow */}
                      <button
                        type="button"
                        aria-label={`${stateMeta.aria} (${stateMeta.btn})`}
                        onClick={onPrimaryVoiceTap}
                        className={`w-14 h-14 sm:w-16 sm:h-16 rounded-full flex items-center justify-center shrink-0 shadow-md active:scale-95 transition-transform text-light-on-primary ${
                          orbActive ? 'live-orb' : 'bg-light-primary hover:bg-light-primary-container'
                        }`}
                      >
                        {voiceState === 'idle' || voiceState === 'paused' || voiceState === 'error' ? (
                          <Mic className="w-6 h-6 sm:w-7 sm:h-7" aria-hidden="true" />
                        ) : voiceState === 'speaking' ? (
                          <Volume2 className="w-6 h-6 sm:w-7 sm:h-7" aria-hidden="true" />
                        ) : (
                          <Pause className="w-6 h-6 sm:w-7 sm:h-7" aria-hidden="true" />
                        )}
                      </button>

                      <div className="flex flex-col gap-0.5 min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2" aria-live="polite">
                          <span
                            className={`w-2 h-2 rounded-full shrink-0 ${
                              voiceState === 'error'
                                ? 'bg-light-error'
                                : orbActive
                                  ? 'bg-light-primary animate-pulse'
                                  : 'bg-light-outline'
                            }`}
                          />
                          <span className="font-body text-label-sm sm:text-label-lg text-light-primary">
                            {stateMeta.label}
                          </span>
                          {(voiceState === 'listening' || voiceState === 'hearing') && (
                            <span className="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
                              {mm}:{ss}
                            </span>
                          )}
                        </div>

                        <div className="flex items-center gap-2">
                          <div className="flex items-center gap-1 h-4" aria-hidden="true">
                            {[0.55, 0.9, 0.7, 1.0, 0.8, 0.6].map((mult, i) => {
                              const hPx =
                                voiceState === 'listening' || voiceState === 'hearing'
                                  ? Math.max(4, Math.round(4 + level * 14 * mult))
                                  : voiceState === 'speaking'
                                    ? Math.round(5 + ((i % 3) + 1) * 3)
                                    : 4
                              return (
                                <span
                                  key={i}
                                  className="w-1 rounded-full bg-light-primary transition-[height] duration-75 motion-reduce:transition-none"
                                  style={{ height: `${hPx}px` }}
                                />
                              )
                            })}
                          </div>
                          <p className="hidden sm:block font-body text-xs text-light-on-surface-variant truncate">
                            {hintLine}
                          </p>
                        </div>

                        {isDebug && (
                          <p className="font-mono text-mono-sm text-light-on-surface-variant">
                            state={voiceState} rms={debugStats.rms} floor={debugStats.floor} thr=
                            {debugStats.threshold}
                          </p>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center gap-1.5 shrink-0">
                      <select
                        id="chat-mobile-voice-lang"
                        name="mobile_voice_language"
                        aria-label={lv.voiceLangCaption}
                        value={voiceLang}
                        onChange={e => onVoiceLangChange(e.target.value)}
                        className="md:hidden min-h-10 max-w-[152px] pl-2.5 rounded-md bg-light-surface-container-lowest border border-light-outline-variant font-body text-xs text-light-on-surface truncate"
                      >
                        {VOICE_LANGS.map(v => (
                          <option key={v.code} value={v.code}>
                            {v.label}
                          </option>
                        ))}
                      </select>

                      <button
                        type="button"
                        aria-label={t.attachPhotoAria}
                        onClick={() => fileInputRef.current?.click()}
                        className="inline-flex items-center justify-center w-11 h-11 rounded-md bg-light-surface-container-lowest hover:bg-light-surface-variant text-light-primary border border-light-outline-variant shrink-0"
                      >
                        <Camera className="w-5 h-5" aria-hidden="true" />
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      aria-label={t.switchVoiceAria}
                      onClick={() => onChatModeChange('voice')}
                      className="inline-flex items-center justify-center w-11 h-11 rounded-full bg-light-surface-variant text-light-primary hover:bg-light-primary hover:text-light-on-primary transition-colors shrink-0"
                    >
                      <Mic className="w-5 h-5" aria-hidden="true" />
                    </button>

                    <button
                      type="button"
                      aria-label={t.attachPhotoAria}
                      onClick={() => fileInputRef.current?.click()}
                      className="inline-flex items-center justify-center w-11 h-11 rounded-md bg-light-surface-container-low hover:bg-light-surface-variant text-light-primary border border-light-outline-variant shrink-0"
                    >
                      <Camera className="w-5 h-5" aria-hidden="true" />
                    </button>

                    <input
                      id="chat-followup-input"
                      name="followup_question"
                      type="text"
                      aria-label={t.followupPh}
                      value={followText}
                      onChange={e => setFollowText(e.target.value)}
                      onKeyDown={e => {
                        if (e.key === 'Enter') handleSubmit()
                      }}
                      placeholder={t.followupPh}
                      className="flex-1 min-w-0 min-h-[44px] px-3.5 py-2 rounded-md bg-light-surface-container-low text-light-on-surface placeholder:text-light-on-surface-variant border border-light-outline-variant font-body text-body-md"
                    />

                    <button
                      type="button"
                      disabled={!canSendFollow}
                      onClick={() => handleSubmit('type')}
                      className="inline-flex items-center justify-center gap-1.5 min-h-[44px] px-4 sm:px-5 rounded-full bg-light-primary text-light-on-primary shadow-sm hover:bg-light-primary-container disabled:opacity-45 disabled:cursor-not-allowed font-body text-label-sm sm:text-label-lg shrink-0"
                    >
                      <Send className="w-4 h-4" aria-hidden="true" />
                      <span className="hidden sm:inline">{t.send}</span>
                    </button>
                  </div>
                )}
              </footer>
            </article>
          </section>

          {/* Right 5 Columns: Local Farm Update + History */}
          <aside className="lg:col-span-5 flex flex-col gap-4 sm:gap-gutter-lg">
            <WeatherSummaryCard
              lang={lang}
              dashboard={dashboard}
              loading={dashboardLoading}
              onOpenProfile={onOpenProfile}
              onToggleReminder={onToggleReminder}
            />

            {/* Recent Chats History */}
            <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-lg shadow-sm border border-light-outline-variant/30 flex flex-col gap-3">
              <header className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <History className="w-5 h-5 text-light-primary" aria-hidden="true" />
                  <h2 className="font-body text-title-md sm:text-headline-md text-light-on-surface">
                    {t.historyTitle}
                  </h2>
                </div>
                <span className="px-2 py-0.5 rounded-full bg-light-surface-container-low font-body text-xs text-light-on-surface-variant">
                  {conversations.length}
                </span>
              </header>

              {conversations.length === 0 ? (
                <p className="font-body text-body-md text-light-on-surface-variant">{t.historyEmpty}</p>
              ) : (
                <div className="flex flex-col gap-2.5">
                  {conversations.slice(0, 6).map(c => (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => openHistoryChat(c.id)}
                      className="w-full min-h-[48px] text-left flex items-center justify-between gap-3 p-3.5 rounded-md bg-light-surface-container-low hover:bg-light-surface-container transition-colors"
                    >
                      <div className="flex flex-col gap-0.5 min-w-0">
                        <span className="font-body text-body-md text-light-on-surface truncate">
                          {c.title}
                        </span>
                        <span className="font-body text-label-sm text-light-on-surface-variant">
                          {formatLocalDate(c.updated_at, lang)}
                        </span>
                      </div>
                      <ChevronRight className="w-5 h-5 text-light-primary shrink-0" />
                    </button>
                  ))}
                </div>
              )}
            </article>
          </aside>
        </div>
      </main>

      {activeSchemeModal?.scheme && (
        <FormHelper
          scheme={activeSchemeModal.scheme}
          lang={lang}
          onClose={() => setActiveSchemeModal(null)}
          onAsk={onSendFollowUp}
          autoSpeakOnOpen={Boolean(activeSchemeModal.autoSpeak)}
          onSpeakSegments={onSpeakSegments}
          onStopAudio={onStopAudio}
          activeSpeechKey={activeSpeechKey}
          activeMessageId={activeMessageId}
          voiceState={voiceState}
        />
      )}
    </div>
  )
}
