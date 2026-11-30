import { useCallback, useEffect, useRef, useState } from 'react'
import { AudioLines, CircleHelp, Cpu, Info, Mic, Send, ShieldCheck, Sprout, Square, Trash2, Volume2 } from 'lucide-react'
import Conversation from './components/Conversation.jsx'
import TopicPanel from './components/TopicPanel.jsx'
import useSpeech from './hooks/useSpeech.js'
import useRecorder from './hooks/useRecorder.js'
import { content, languages } from './locales/content.js'
import { liveContent, lookupStatus } from './locales/live.js'
import { modeContent } from './locales/modes.js'
import { getCapabilities, newSessionId, resetSession, sendQuestion } from './services/api.js'

function initialLanguage() {
  try {
    const saved = localStorage.getItem('kisan-mitra-language')
    return languages.find(item => item.code === saved) ?? languages[0]
  } catch {
    return languages[0]
  }
}

export default function App() {
  const [language, setLanguage] = useState(initialLanguage)
  const [draft, setDraft] = useState('')
  const [turns, setTurns] = useState([])
  const [pending, setPending] = useState(null)
  const [error, setError] = useState('')
  const [confirmation, setConfirmation] = useState(false)
  const [session, setSession] = useState(newSessionId)
  const [capabilities, setCapabilities] = useState(null)
  const [modeFailed, setModeFailed] = useState(false)
  const [modeAttempt, setModeAttempt] = useState(0)
  const speech = useSpeech(capabilities?.providers.speech_synthesis)
  const recorder = useRecorder()
  const { speak, tryGreeting, stopAudio, markInteracted } = speech
  const request = useRef(null)
  const draftInput = useRef(null)
  const currentLanguage = useRef(language)
  const translations = content[language.code]
  const mode = modeContent[language.code]
  const labels = { ...translations, ...mode, live: liveContent[language.code], errors: { ...translations.errors, ...mode.errors } }
  const ai = capabilities?.mode === 'ai'
  const speechProvider = capabilities?.speech_recognition_by_language?.[language.code]
  const providers = capabilities && { ...capabilities.providers,
    speech_recognition: speechProvider ?? capabilities.providers.speech_recognition }
  const voice = ai ? recorder : speech
  const capturing = ['starting', 'listening'].includes(voice.status)
  const transcribing = voice.status === 'transcribing'
  const busy = capturing || transcribing || Boolean(pending) || !capabilities
  const timeoutMs = capabilities?.ai_timeout_seconds ? capabilities.ai_timeout_seconds * 1000 : 15000

  useEffect(() => {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 5000)
    let mounted = true
    setModeFailed(false)
    getCapabilities(controller.signal).then(result => {
      if (!mounted) return
      if (!['default', 'ai'].includes(result.mode)) throw new Error('Invalid mode')
      setCapabilities(result)
    }).catch(() => {
      if (mounted) setModeFailed(true)
    }).finally(() => clearTimeout(timer))
    return () => {
      mounted = false
      controller.abort()
      clearTimeout(timer)
    }
  }, [modeAttempt])

  useEffect(() => {
    document.documentElement.lang = language.code
    try {
      localStorage.setItem('kisan-mitra-language', language.code)
    } catch {
      // Language selection still works for this page.
    }
    const greet = () => tryGreeting(labels.greeting, language.locale)
    greet()
    window.speechSynthesis?.addEventListener('voiceschanged', greet)
    return () => window.speechSynthesis?.removeEventListener('voiceschanged', greet)
  }, [language, labels.greeting, tryGreeting])

  useEffect(() => () => request.current?.abort(), [])

  function chooseLanguage(next) {
    if (next.code === language.code) return
    speech.abortListening()
    recorder.cancel()
    stopAudio()
    speech.clearMicError()
    recorder.clearError()
    currentLanguage.current = next
    setLanguage(next)
  }

  const ask = useCallback(async (value) => {
    const question = value.trim()
    if (!question || request.current) return
    markInteracted()
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), timeoutMs + 5000)
    const entry = {
      id: newSessionId(), question, language: language.code,
      phase: capabilities?.live_weather ? lookupStatus(question, turns.at(-1)) : null,
    }
    request.current = controller
    setPending(entry)
    setConfirmation(false)
    setError('')
    setDraft('')
    stopAudio()
    try {
      const response = await sendQuestion(session, language.code, question, controller.signal)
      if (request.current !== controller) return
      setTurns(previous => [...previous, { ...entry, ...response }].slice(-10))
      if (currentLanguage.current.code === language.code) speak(response.answer, language.locale)
    } catch (failure) {
      if (request.current === controller) {
        setDraft(question)
        setError(failure.code || (ai && controller.signal.aborted ? 'ai_timeout' : 'server'))
      }
    } finally {
      clearTimeout(timeout)
      if (request.current === controller) {
        request.current = null
        setPending(null)
      }
    }
  }, [ai, capabilities?.live_weather, language, markInteracted, session, speak, stopAudio, timeoutMs, turns])

  function handleMic() {
    markInteracted()
    setError('')
    setConfirmation(false)
    const handleTranscript = (text, lowConfidence) => {
      if (lowConfidence) {
        setDraft(text)
        setConfirmation(true)
        draftInput.current?.focus()
      } else {
        ask(text)
      }
    }
    if (ai) {
      stopAudio()
      recorder.toggle(language.code, timeoutMs, handleTranscript)
    } else {
      speech.toggleMic(language.locale, handleTranscript)
    }
  }

  function clear() {
    const current = request.current
    request.current = null
    current?.abort()
    speech.abortListening()
    recorder.cancel()
    stopAudio()
    speech.clearMicError()
    recorder.clearError()
    setTurns([])
    setPending(null)
    setDraft('')
    setError('')
    setConfirmation(false)
    // A new ID also isolates an aborted request that had already reached the server.
    setSession(newSessionId())
    resetSession(session).catch(() => {})
  }

  const micStatus = voice.status === 'listening' ? labels.listening
    : voice.status === 'starting' ? labels.permission
    : transcribing ? labels.transcribing : pending ? labels.live[pending.phase] || labels.sending : labels.ready
  const micIssue = ai ? recorder.error : speech.micError

  return (
    <>
      <header className="site-header">
        <div className="shell header-inner">
          <div className="brand">
            <span className="brand-icon"><Sprout aria-hidden="true" size={25} /></span>
            <span><strong>{labels.brand}</strong><small>{labels.brandSub}</small></span>
          </div>
          <div className="language-switch" role="group" aria-label={labels.language}>
            {languages.map(option => (
              <button key={option.code} type="button" lang={option.code}
                aria-pressed={option.code === language.code} onClick={() => chooseLanguage(option)}>
                {option.name}
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="shell">
        <section className="welcome">
          <h1>{labels.welcome}</h1>
          <p>{labels.tagline}</p>
          <div className="flex flex-wrap gap-2">
            <button className="welcome-button" type="button" disabled={busy}
              onClick={() => { markInteracted(); speak(labels.greeting, language.locale) }}>
              <Volume2 size={18} aria-hidden="true" /> {labels.listen}
            </button>
            {speech.speaking && (
              <button className="welcome-button" type="button" onClick={stopAudio}>
                <Square size={14} aria-hidden="true" /> {labels.stop}
              </button>
            )}
          </div>
        </section>

        <div className="mode-bar" role="status">
          <Cpu size={19} aria-hidden="true" />
          {capabilities ? (
            <div>
              <strong>{labels.modes[capabilities.mode]}</strong>
              <span>{Object.values(providers).map(provider => labels.providers[provider] ?? provider).join(' · ')}</span>
            </div>
          ) : modeFailed ? (
            <div className="flex flex-wrap items-center gap-2">
              <span>{labels.modeError}</span>
              <button className="audio-button" type="button" onClick={() => setModeAttempt(index => index + 1)}>{labels.retry}</button>
            </div>
          ) : <span>{labels.modeLoading}</span>}
        </div>

        <div className="workspace">
          <section className="panel assistant" aria-labelledby="assistant">
            <header className="assistant-header">
              <div className="assistant-heading">
                <span className="voice-icon"><AudioLines size={22} aria-hidden="true" /></span>
                <h2 id="assistant">{labels.assistant}</h2>
              </div>
              <button className="clear-button" type="button" onClick={clear}
                disabled={!(turns.length || pending || draft || capturing || transcribing || error || micIssue || speech.speaking)}>
                <Trash2 size={17} aria-hidden="true" /> {labels.clear}
              </button>
            </header>

            <div className="assistant-body">
              <div className="mic-area">
                <p className="muted">{labels.intro}</p>
                <div className={`mic-ring ${capturing ? 'recording' : ''}`}>
                  <button className="mic-button" type="button" onClick={handleMic}
                    disabled={Boolean(voice.restriction || pending || transcribing || !capabilities)} aria-pressed={capturing}
                    aria-label={capturing ? labels.stopMic : labels.mic}>
                    {capturing ? <Square size={31} /> : <Mic size={41} strokeWidth={1.8} />}
                  </button>
                </div>
                <p className="mic-status" role="status">
                  {capturing && <span className="wave" aria-hidden="true"><i /><i /><i /><i /><i /></span>}
                  {!capabilities ? (modeFailed ? labels.modeError : labels.modeLoading)
                    : voice.restriction ? labels.errors[voice.restriction] : micStatus}
                </p>
              </div>

              {micIssue && !voice.restriction && <p className="notice" role="alert"><Info size={18} />{labels.errors[micIssue] || labels.errors.speech}</p>}
              {speech.audioError && <p className="notice" role="status"><Info size={18} />{labels.errors[speech.audioError]}</p>}
              <Conversation turns={turns} pending={pending} labels={labels}
                canPlay={!busy} speaking={speech.speaking} onPlay={speak} onStop={stopAudio} />
              {error && <p className="notice" role="alert"><Info size={18} />{labels.errors[error] || labels.errors.server}</p>}
              {confirmation && <p id="confirm" className="notice" role="status"><CircleHelp size={18} />{labels.confirm}</p>}
              <form className="ask-form" onSubmit={event => { event.preventDefault(); if (!busy) ask(draft) }}>
                <input ref={draftInput} name="question" aria-label={labels.input}
                  aria-describedby={confirmation ? 'confirm' : undefined}
                  maxLength={600} placeholder={labels.type} value={draft} readOnly={Boolean(pending)}
                  onChange={event => setDraft(event.target.value)} />
                <button type="submit" disabled={busy || !draft.trim()} className="send-button">
                  <Send size={18} aria-hidden="true" /> <span>{labels.send}</span>
                </button>
              </form>
            </div>
          </section>
          <TopicPanel labels={labels} disabled={busy} onAsk={ask} />
        </div>

        <footer className="site-footer">
          <ShieldCheck size={20} aria-hidden="true" />
          <div><strong>{labels.prototype}</strong> <span>{labels.footer} {labels.limits}</span></div>
        </footer>
      </main>
    </>
  )
}
