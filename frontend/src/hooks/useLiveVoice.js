import { useCallback, useEffect, useRef, useState } from 'react'
import { synthesizeSpeech, transcribeAudio } from '../services/api.js'

export const VAD_CONFIG = {
  RMS_INTERVAL_MS: 50,
  CALIBRATION_MS: 500,
  MIN_LEVEL: 0.015,
  FLOOR_MULTIPLIER: 3,
  SPEECH_START_MS: 150,
  SPEECH_END_SILENCE_MS: 1200,
  MIN_UTTERANCE_MS: 600,
  MAX_UTTERANCE_MS: 25000,
  IDLE_PAUSE_MS: 20000,
  POST_SPEAK_COOLDOWN_MS: 700,
  MAX_CONSECUTIVE_STT_ERRORS: 2,
  MIN_TRANSCRIPT_CHARS: 2,
}

const MIME_TYPES = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm']
const BROWSER_TTS_LANGS = {
  mr: 'mr-IN',
  hi: 'hi-IN',
  en: 'en-IN',
  kn: 'kn-IN',
  ta: 'ta-IN',
  te: 'te-IN',
  ml: 'ml-IN',
}

function speakWithBrowserFallback(text, langCode, slow, signal) {
  return new Promise((resolve, reject) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      reject(new Error('browser_tts_unavailable'))
      return
    }
    if (signal?.aborted) {
      resolve()
      return
    }
    const synth = window.speechSynthesis
    synth.cancel()
    const utter = new SpeechSynthesisUtterance(text)
    const bcp47 = BROWSER_TTS_LANGS[langCode] || 'en-IN'
    utter.lang = bcp47
    utter.rate = slow ? 0.88 : 1.0
    const voices = synth.getVoices?.() || []
    const prefix = bcp47.split('-')[0].toLowerCase()
    const match =
      voices.find(v => (v.lang || '').toLowerCase() === bcp47.toLowerCase()) ||
      voices.find(v => (v.lang || '').toLowerCase().startsWith(prefix))
    if (match) utter.voice = match

    const onAbort = () => {
      synth.cancel()
      resolve()
    }
    signal?.addEventListener('abort', onAbort, { once: true })
    const cleanup = () => signal?.removeEventListener('abort', onAbort)
    utter.onend = () => {
      cleanup()
      resolve()
    }
    utter.onerror = e => {
      cleanup()
      if (e?.error === 'canceled' || e?.error === 'interrupted' || signal?.aborted) resolve()
      else reject(new Error('browser_tts_error'))
    }
    synth.speak(utter)
  })
}
// Tiny valid silent WAV used to unlock HTMLAudioElement on iOS Safari inside the first user tap.
const SILENT_WAV =
  'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA'

const FILLER_TOKENS = new Set([
  'hmm', 'hm', 'uh', 'um', 'ah', 'eh', 'oh', 'ha', 'mm',
  'हम्', 'हम', 'हम्म', 'हं', 'ह', 'अं', 'अह', 'उम', 'हा', 'अ', 'आ',
])

function isNoiseOrFillerTranscript(text) {
  const clean = (text || '').replace(/[^\p{L}\p{N}\s]/gu, ' ').trim().toLowerCase()
  if (clean.length < VAD_CONFIG.MIN_TRANSCRIPT_CHARS) return true
  const words = clean.split(/\s+/).filter(Boolean)
  if (!words.length) return true
  return words.every(w => w.length <= 1 || FILLER_TOKENS.has(w))
}

function splitSentences(text) {
  const parts = (text || '')
    .split(/(?<=[.।!?])\s+|\n+/)
    .map(s => s.trim())
    .filter(Boolean)
  return parts.length ? parts : text ? [text] : []
}

function classifyMicError(err) {
  if (!err) return 'no_mic'
  if (err.name === 'NotAllowedError' || err.name === 'SecurityError') return 'mic_denied'
  if (err.name === 'NotFoundError' || err.name === 'NotReadableError') return 'no_mic'
  return 'no_mic'
}

export default function useLiveVoice({
  voiceLang,
  voiceGender = 'female',
  slowSpeech,
  continuousListening = true,
  onUtterance,
  onAbortAsk,
}) {
  const [voiceState, setVoiceState] = useState('idle') // idle | listening | hearing | transcribing | thinking | speaking | paused | error
  const [voiceErrorCode, setVoiceErrorCode] = useState('')
  const [elapsedSeconds, setElapsedSeconds] = useState(0)
  const [level, setLevel] = useState(0)
  const [debugStats, setDebugStats] = useState({ rms: 0, floor: 0, threshold: VAD_CONFIG.MIN_LEVEL })
  const [activeSpeechKey, setActiveSpeechKey] = useState(null)
  const [activeMessageId, setActiveMessageId] = useState(null)
  const [isAudioPaused, setIsAudioPaused] = useState(false)
  const [isWelcomePlaying, setIsWelcomePlaying] = useState(false)

  const stateRef = useRef('idle')
  const voiceSessionActiveRef = useRef(false)
  const continuousRef = useRef(continuousListening)
  const voiceLangRef = useRef(voiceLang)
  const voiceGenderRef = useRef(voiceGender)
  const slowSpeechRef = useRef(slowSpeech)
  const onUtteranceRef = useRef(onUtterance)
  const onAbortAskRef = useRef(onAbortAsk)

  continuousRef.current = continuousListening
  voiceLangRef.current = voiceLang
  voiceGenderRef.current = voiceGender === 'male' ? 'male' : 'female'
  slowSpeechRef.current = slowSpeech
  onUtteranceRef.current = onUtterance
  onAbortAskRef.current = onAbortAsk

  const streamRef = useRef(null)
  const audioCtxRef = useRef(null)
  const analyserRef = useRef(null)
  const recorderRef = useRef(null)
  const chunksRef = useRef([])
  const vadTimerRef = useRef(null)
  const secTimerRef = useRef(null)
  const cooldownTimerRef = useRef(null)
  const sttAbortRef = useRef(null)
  const ttsAbortRef = useRef(null)
  const consecutiveSttErrsRef = useRef(0)
  const isDebugRef = useRef(
    typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('debug') === '1',
  )

  // Persistent single HTMLAudioElement for all TTS playback (iOS Safari requirement).
  const audioElRef = useRef(typeof Audio !== 'undefined' ? new Audio() : null)
  const audioUrlRef = useRef('')
  const audioUnlockedRef = useRef(false)
  const usingBrowserTtsRef = useRef(false)

  const updateState = useCallback(next => {
    stateRef.current = next
    setVoiceState(next)
  }, [])

  const unlockAudio = useCallback(() => {
    if (audioUnlockedRef.current || !audioElRef.current) return
    audioUnlockedRef.current = true
    try {
      audioElRef.current.src = SILENT_WAV
      const p = audioElRef.current.play()
      if (p?.catch) p.catch(() => {})
    } catch {
      // ignore unlock error
    }
  }, [])

  const stopAudio = useCallback(() => {
    ttsAbortRef.current?.abort()
    ttsAbortRef.current = null
    setActiveSpeechKey(null)
    setActiveMessageId(null)
    setIsAudioPaused(false)
    setIsWelcomePlaying(false)
    if (usingBrowserTtsRef.current && typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel()
    }
    usingBrowserTtsRef.current = false
    const el = audioElRef.current
    if (el) {
      el.onended = null
      el.onerror = null
      el.pause()
      el.removeAttribute('src')
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current)
      audioUrlRef.current = ''
    }
    if (stateRef.current === 'speaking') {
      updateState(continuousRef.current && voiceSessionActiveRef.current ? 'paused' : 'idle')
    }
  }, [updateState])

  const clearTimers = useCallback(() => {
    clearInterval(vadTimerRef.current)
    clearInterval(secTimerRef.current)
    clearTimeout(cooldownTimerRef.current)
    vadTimerRef.current = null
    secTimerRef.current = null
    cooldownTimerRef.current = null
  }, [])

  const stopStream = useCallback(() => {
    clearTimers()
    sttAbortRef.current?.abort()
    sttAbortRef.current = null
    const rec = recorderRef.current
    recorderRef.current = null
    if (rec) {
      rec.ondataavailable = null
      rec.onstop = null
      if (rec.state === 'recording') {
        try {
          rec.stop()
        } catch {
          // ignore
        }
      }
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop())
      streamRef.current = null
    }
    if (audioCtxRef.current && audioCtxRef.current.state !== 'closed') {
      audioCtxRef.current.close().catch(() => {})
      audioCtxRef.current = null
      analyserRef.current = null
    }
    setLevel(0)
  }, [clearTimers])

  const pauseListening = useCallback(
    (reasonCode = '') => {
      stopStream()
      stopAudio()
      onAbortAskRef.current?.()
      setVoiceErrorCode(reasonCode)
      updateState('paused')
    },
    [stopAudio, stopStream, updateState],
  )

  const ensureMicStream = useCallback(async () => {
    if (streamRef.current && streamRef.current.getTracks().some(t => t.readyState === 'live')) {
      if (audioCtxRef.current?.state === 'suspended') {
        await audioCtxRef.current.resume().catch(() => {})
      }
      return streamRef.current
    }
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      throw Object.assign(new Error('no_mic'), { name: 'NotFoundError' })
    }
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    })
    streamRef.current = stream

    const Ctx = window.AudioContext || window.webkitAudioContext
    if (Ctx) {
      const ctx = new Ctx()
      if (ctx.state === 'suspended') await ctx.resume().catch(() => {})
      const source = ctx.createMediaStreamSource(stream)
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 1024
      source.connect(analyser)
      audioCtxRef.current = ctx
      analyserRef.current = analyser
    }
    return stream
  }, [])

  const startListening = useCallback(async () => {
    clearTimers()
    stopAudio()
    setVoiceErrorCode('')
    setElapsedSeconds(0)

    let stream
    try {
      stream = await ensureMicStream()
    } catch (err) {
      const code = classifyMicError(err)
      stopStream()
      setVoiceErrorCode(code)
      updateState('error')
      return
    }

    const startRecorder = () => {
      chunksRef.current = []
      const mimeType = MIME_TYPES.find(m => MediaRecorder.isTypeSupported(m))
      const rec = new MediaRecorder(stream, mimeType ? { mimeType } : {})
      rec.ondataavailable = e => {
        if (e.data?.size) chunksRef.current.push(e.data)
      }
      recorderRef.current = rec
      rec.start()
      return rec
    }

    try {
      startRecorder()
    } catch {
      stopStream()
      try {
        stream = await ensureMicStream()
        startRecorder()
      } catch (err) {
        const code = classifyMicError(err)
        stopStream()
        setVoiceErrorCode(code)
        updateState('error')
        return
      }
    }
    updateState('listening')

    secTimerRef.current = setInterval(() => {
      setElapsedSeconds(s => s + 1)
    }, 1000)

    // Push-to-talk mode: wait for manual tap to stop & transcribe.
    if (!continuousRef.current) return

    const analyser = analyserRef.current
    const buf = analyser ? new Float32Array(analyser.fftSize) : null
    const startedAt = performance.now()
    let floorSum = 0
    let floorCount = 0
    let floor = 0
    let speechAboveAt = 0
    let speechStartedAt = 0
    let silenceBelowAt = 0

    vadTimerRef.current = setInterval(() => {
      if (!['listening', 'hearing'].includes(stateRef.current)) return
      const now = performance.now()
      let rms = 0
      if (analyser && buf) {
        analyser.getFloatTimeDomainData(buf)
        let sum = 0
        for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i]
        rms = Math.sqrt(sum / buf.length)
      }

      const normLevel = Math.min(1, rms / 0.12)
      setLevel(normLevel)

      const elapsed = now - startedAt
      if (elapsed <= VAD_CONFIG.CALIBRATION_MS) {
        floorSum += rms
        floorCount += 1
        floor = floorCount ? floorSum / floorCount : 0
        if (isDebugRef.current) {
          setDebugStats({
            rms: Number(rms.toFixed(4)),
            floor: Number(floor.toFixed(4)),
            threshold: Number(Math.max(floor * VAD_CONFIG.FLOOR_MULTIPLIER, VAD_CONFIG.MIN_LEVEL).toFixed(4)),
          })
        }
        return
      }

      const threshold = Math.max(floor * VAD_CONFIG.FLOOR_MULTIPLIER, VAD_CONFIG.MIN_LEVEL)
      if (isDebugRef.current) {
        setDebugStats({
          rms: Number(rms.toFixed(4)),
          floor: Number(floor.toFixed(4)),
          threshold: Number(threshold.toFixed(4)),
        })
      }

      if (stateRef.current === 'listening') {
        if (rms > threshold) {
          if (!speechAboveAt) speechAboveAt = now
          if (now - speechAboveAt >= VAD_CONFIG.SPEECH_START_MS) {
            speechStartedAt = speechAboveAt
            silenceBelowAt = 0
            updateState('hearing')
          }
        } else {
          speechAboveAt = 0
          if (elapsed >= VAD_CONFIG.IDLE_PAUSE_MS) {
            pauseListening('idle_timeout')
          }
        }
        return
      }

      // stateRef.current === 'hearing'
      const utteranceMs = now - speechStartedAt
      if (rms <= threshold) {
        if (!silenceBelowAt) silenceBelowAt = now
      } else {
        silenceBelowAt = 0
      }

      const endedBySilence = silenceBelowAt && now - silenceBelowAt >= VAD_CONFIG.SPEECH_END_SILENCE_MS
      const hitMax = utteranceMs >= VAD_CONFIG.MAX_UTTERANCE_MS

      if (endedBySilence || hitMax) {
        const activeRec = recorderRef.current
        if (!activeRec || activeRec.state !== 'recording') return

        // Ignore short coughs / clicks (< 600ms) without calling /api/stt.
        if (!hitMax && utteranceMs < VAD_CONFIG.MIN_UTTERANCE_MS) {
          activeRec.onstop = () => {
            if (stateRef.current === 'listening') startRecorder()
          }
          speechAboveAt = 0
          speechStartedAt = 0
          silenceBelowAt = 0
          updateState('listening')
          activeRec.stop()
          return
        }

        clearTimers()
        updateState('transcribing')
        activeRec.onstop = async () => {
          const blob = new Blob(chunksRef.current, { type: activeRec.mimeType || 'audio/webm' })
          chunksRef.current = []
          if (!blob.size) {
            if (continuousRef.current) startListening()
            else updateState('idle')
            return
          }
          const ctrl = new AbortController()
          sttAbortRef.current = ctrl
          try {
            const res = await transcribeAudio(blob, voiceLangRef.current, ctrl.signal)
            if (sttAbortRef.current !== ctrl) return
            sttAbortRef.current = null
            const text = (res?.text || '').trim()
            if (isNoiseOrFillerTranscript(text)) {
              if (continuousRef.current) startListening()
              else updateState('idle')
              return
            }
            consecutiveSttErrsRef.current = 0
            updateState('thinking')
            onUtteranceRef.current?.(text)
          } catch (err) {
            if (ctrl.signal.aborted) return
            sttAbortRef.current = null
            consecutiveSttErrsRef.current += 1
            if (err?.status === 429) {
              pauseListening('rate_limit')
            } else if (consecutiveSttErrsRef.current >= VAD_CONFIG.MAX_CONSECUTIVE_STT_ERRORS) {
              pauseListening('stt_paused')
            } else {
              setVoiceErrorCode('stt_failed')
              if (continuousRef.current) startListening()
              else updateState('error')
            }
          }
        }
        activeRec.stop()
      }
    }, VAD_CONFIG.RMS_INTERVAL_MS)
  }, [clearTimers, ensureMicStream, pauseListening, stopAudio, stopStream, updateState])

  const finishPushToTalk = useCallback(() => {
    const activeRec = recorderRef.current
    if (!activeRec || activeRec.state !== 'recording') return
    clearTimers()
    updateState('transcribing')
    activeRec.onstop = async () => {
      const blob = new Blob(chunksRef.current, { type: activeRec.mimeType || 'audio/webm' })
      chunksRef.current = []
      if (!blob.size) {
        updateState('idle')
        return
      }
      const ctrl = new AbortController()
      sttAbortRef.current = ctrl
      try {
        const res = await transcribeAudio(blob, voiceLangRef.current, ctrl.signal)
        if (sttAbortRef.current !== ctrl) return
        sttAbortRef.current = null
        const text = (res?.text || '').trim()
        if (isNoiseOrFillerTranscript(text)) {
          updateState('idle')
          return
        }
        consecutiveSttErrsRef.current = 0
        updateState('thinking')
        onUtteranceRef.current?.(text)
      } catch (err) {
        if (ctrl.signal.aborted) return
        sttAbortRef.current = null
        setVoiceErrorCode(err?.status === 429 ? 'rate_limit' : 'stt_failed')
        updateState('error')
      }
    }
    activeRec.stop()
  }, [clearTimers, updateState])

  const pauseAudio = useCallback(() => {
    if (usingBrowserTtsRef.current && typeof window !== 'undefined' && 'speechSynthesis' in window) {
      const synth = window.speechSynthesis
      if (synth.paused) {
        synth.resume()
        setIsAudioPaused(false)
      } else if (synth.speaking) {
        synth.pause()
        setIsAudioPaused(true)
      }
      return
    }
    const el = audioElRef.current
    if (!el || !el.src) return
    if (el.paused) {
      el.play().catch(() => {})
      setIsAudioPaused(false)
    } else {
      el.pause()
      setIsAudioPaused(true)
    }
  }, [])

  const speakSegments = useCallback(
    async (
      segments,
      langOverride,
      { messageId = null, startIndex = 0, autoListenAfter = true, isWelcome = false } = {},
    ) => {
      const canAutoListen = () =>
        Boolean(autoListenAfter && !isWelcome && continuousRef.current && voiceSessionActiveRef.current)
      const list = (segments || []).filter(s => s && s.text && s.text.trim())
      const slice = startIndex > 0 ? list.slice(startIndex) : list
      if (!slice.length) {
        if (canAutoListen()) {
          cooldownTimerRef.current = setTimeout(() => startListening(), VAD_CONFIG.POST_SPEAK_COOLDOWN_MS)
        } else if (!isWelcome) {
          updateState('idle')
        }
        return
      }

      clearTimers()
      stopAudio()
      const ctrl = new AbortController()
      ttsAbortRef.current = ctrl
      setActiveMessageId(messageId)
      setIsAudioPaused(false)
      if (isWelcome) {
        setIsWelcomePlaying(true)
      } else {
        updateState('speaking')
      }

      const el = audioElRef.current
      if (!el) return

      const targetLang = langOverride || voiceLangRef.current
      const preferredGender = voiceGenderRef.current
      try {
        let nextPromise = synthesizeSpeech(slice[0].text, targetLang, preferredGender, ctrl.signal)
        nextPromise.catch(() => {})
        for (let i = 0; i < slice.length; i++) {
          if (ctrl.signal.aborted) return
          const seg = slice[i]
          if (!isWelcome) setActiveSpeechKey(seg.key)
          let blob = null
          try {
            const res = await nextPromise
            blob = res?.blob || null
          } catch {
            blob = null
          }
          if (ctrl.signal.aborted) return
          nextPromise =
            i + 1 < slice.length
              ? synthesizeSpeech(slice[i + 1].text, targetLang, preferredGender, ctrl.signal)
              : null
          if (nextPromise) nextPromise.catch(() => {})

          if (blob) {
            usingBrowserTtsRef.current = false
            const url = URL.createObjectURL(blob)
            audioUrlRef.current = url
            el.src = url
            el.playbackRate = slowSpeechRef.current ? 0.88 : 1.0

            await new Promise((resolve, reject) => {
              el.onended = resolve
              el.onerror = () => reject(new Error('audio_playback_error'))
              el.play().catch(reject)
            })

            URL.revokeObjectURL(url)
            audioUrlRef.current = ''
          } else {
            usingBrowserTtsRef.current = true
            await speakWithBrowserFallback(seg.text, targetLang, slowSpeechRef.current, ctrl.signal)
            usingBrowserTtsRef.current = false
          }
        }

        if (!ctrl.signal.aborted) {
          setActiveSpeechKey(null)
          setActiveMessageId(null)
          setIsAudioPaused(false)
          setIsWelcomePlaying(false)
          if (!isWelcome && canAutoListen() && stateRef.current === 'speaking') {
            cooldownTimerRef.current = setTimeout(() => startListening(), VAD_CONFIG.POST_SPEAK_COOLDOWN_MS)
          } else if (!isWelcome) {
            updateState('idle')
          }
        }
      } catch {
        if (!ctrl.signal.aborted) {
          stopAudio()
          if (!isWelcome) {
            updateState(canAutoListen() ? 'paused' : 'idle')
          }
        }
      }
    },
    [startListening, stopAudio, updateState],
  )

  const speakText = useCallback(
    async (text, langOverride, options = {}) => {
      const segs = splitSentences(text).map((s, i) => ({ key: `seg-${i}`, text: s }))
      return speakSegments(segs, langOverride, options)
    },
    [speakSegments],
  )

  const handlePrimaryTap = useCallback(() => {
    unlockAudio()
    voiceSessionActiveRef.current = true
    const st = stateRef.current
    if (st === 'idle' || st === 'paused' || st === 'error') {
      consecutiveSttErrsRef.current = 0
      startListening()
      return
    }
    if (st === 'listening' || st === 'hearing') {
      if (!continuousRef.current) {
        finishPushToTalk()
      } else {
        pauseListening('')
      }
      return
    }
    if (st === 'speaking') {
      // Barge-in: stop TTS immediately and go straight to listening.
      stopAudio()
      startListening()
      return
    }
    if (st === 'transcribing' || st === 'thinking') {
      onAbortAskRef.current?.()
      pauseListening('')
    }
  }, [finishPushToTalk, pauseListening, startListening, stopAudio, unlockAudio])

  const activateVoiceSession = useCallback(() => {
    voiceSessionActiveRef.current = true
  }, [])

  const deactivateVoiceSession = useCallback(() => {
    voiceSessionActiveRef.current = false
  }, [])

  const resetToIdle = useCallback(
    ({ deactivateSession = false } = {}) => {
      if (deactivateSession) voiceSessionActiveRef.current = false
      stopStream()
      stopAudio()
      setVoiceErrorCode('')
      setElapsedSeconds(0)
      updateState('idle')
    },
    [stopAudio, stopStream, updateState],
  )

  // Pause & release mic when tab becomes hidden; clean up on unmount.
  useEffect(() => {
    const onVisibility = () => {
      if (document.visibilityState === 'hidden' && ['listening', 'hearing'].includes(stateRef.current)) {
        pauseListening('')
      }
    }
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      document.removeEventListener('visibilitychange', onVisibility)
      stopStream()
      stopAudio()
    }
  }, [pauseListening, stopAudio, stopStream])

  return {
    voiceState,
    setVoiceState: updateState,
    voiceErrorCode,
    elapsedSeconds,
    level,
    debugStats,
    isDebug: isDebugRef.current,
    activeSpeechKey,
    activeMessageId,
    isAudioPaused,
    isWelcomePlaying,
    isVoiceSessionActive: () => voiceSessionActiveRef.current,
    activateVoiceSession,
    deactivateVoiceSession,
    handlePrimaryTap,
    startListening,
    pauseListening,
    speakSegments,
    speakText,
    pauseAudio,
    stopAudio,
    resetToIdle,
  }
}
