import { useCallback, useEffect, useRef, useState } from 'react'
import { synthesizeSpeech, transcribeAudio } from '../services/api.js'

export const VAD_CONFIG = {
  RMS_INTERVAL_MS: 50,
  CALIBRATION_MS: 400,
  MIN_LEVEL: 0.012,
  MAX_START_THRESHOLD: 0.045,
  MAX_END_THRESHOLD: 0.042,
  PEAK_DROP_RATIO: 0.35,
  FLOOR_MULTIPLIER: 2.5,
  SPEECH_START_MS: 150,
  SPEECH_END_SILENCE_MS: 1200,
  SILENCE_BOUNCE_TOLERANCE_FRAMES: 2,
  MIN_UTTERANCE_MS: 600,
  MAX_UTTERANCE_MS: 25000,
  IDLE_PAUSE_MS: 20000,
  POST_SPEAK_COOLDOWN_MS: 700,
  MAX_CONSECUTIVE_STT_ERRORS: 2,
  MIN_TRANSCRIPT_CHARS: 2,
}

export function createVadState(startedAt) {
  return {
    startedAt,
    floorSum: 0,
    floorCount: 0,
    floor: 0,
    speechAboveAt: 0,
    speechStartedAt: 0,
    silenceBelowAt: 0,
    loudBounceFrames: 0,
    peakRms: 0,
    hadSpeechSignal: false,
  }
}

export function stepVad(vad, currentState, rms, now, cfg = VAD_CONFIG) {
  if (rms >= cfg.MIN_LEVEL * 0.7) {
    vad.hadSpeechSignal = true
  }
  const elapsed = now - vad.startedAt
  const computeStartThreshold = () =>
    Math.min(cfg.MAX_START_THRESHOLD, Math.max(vad.floor * cfg.FLOOR_MULTIPLIER, cfg.MIN_LEVEL))

  if (currentState === 'listening' && elapsed <= cfg.CALIBRATION_MS) {
    // Only sample quiet ambient frames so immediate speech after tapping never locks out threshold.
    if (rms < cfg.MAX_START_THRESHOLD) {
      vad.floorSum += rms
      vad.floorCount += 1
      vad.floor = vad.floorSum / vad.floorCount
      return { action: 'calibrating', threshold: computeStartThreshold(), utteranceMs: 0 }
    }
  }

  const startThreshold = computeStartThreshold()

  if (currentState === 'listening') {
    if (rms > startThreshold) {
      if (!vad.speechAboveAt) vad.speechAboveAt = now
      if (now - vad.speechAboveAt >= cfg.SPEECH_START_MS) {
        vad.speechStartedAt = vad.speechAboveAt
        vad.silenceBelowAt = 0
        vad.loudBounceFrames = 0
        vad.peakRms = Math.min(0.16, rms)
        vad.hadSpeechSignal = true
        return { action: 'start_hearing', threshold: startThreshold, utteranceMs: now - vad.speechStartedAt }
      }
    } else {
      vad.speechAboveAt = 0
      vad.floor = vad.floor ? vad.floor * 0.92 + rms * 0.08 : rms
      if (elapsed >= cfg.IDLE_PAUSE_MS) {
        return { action: 'idle_timeout', threshold: startThreshold, utteranceMs: 0 }
      }
    }
    return { action: 'none', threshold: startThreshold, utteranceMs: 0 }
  }

  // currentState === 'hearing'
  const utteranceMs = now - vad.speechStartedAt
  const endThreshold = Math.max(
    startThreshold * 0.85,
    cfg.MIN_LEVEL,
    Math.min(cfg.MAX_END_THRESHOLD, vad.peakRms * cfg.PEAK_DROP_RATIO),
  )

  if (rms <= endThreshold) {
    vad.loudBounceFrames = 0
    if (!vad.silenceBelowAt) vad.silenceBelowAt = now
  } else {
    const clamped = Math.min(0.16, rms)
    vad.peakRms = vad.peakRms ? vad.peakRms * 0.85 + clamped * 0.15 : clamped
    vad.loudBounceFrames += 1
    if (vad.loudBounceFrames >= cfg.SILENCE_BOUNCE_TOLERANCE_FRAMES) {
      vad.silenceBelowAt = 0
    }
  }

  const endedBySilence = Boolean(vad.silenceBelowAt && now - vad.silenceBelowAt >= cfg.SPEECH_END_SILENCE_MS)
  const hitMax = utteranceMs >= cfg.MAX_UTTERANCE_MS

  if (endedBySilence || hitMax) {
    if (!hitMax && utteranceMs < cfg.MIN_UTTERANCE_MS) {
      vad.speechAboveAt = 0
      vad.speechStartedAt = 0
      vad.silenceBelowAt = 0
      vad.loudBounceFrames = 0
      vad.peakRms = 0
      return { action: 'ignore_short', threshold: endThreshold, utteranceMs }
    }
    return { action: 'stop_and_transcribe', threshold: endThreshold, utteranceMs }
  }

  return { action: 'none', threshold: endThreshold, utteranceMs }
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
  const sourceNodeRef = useRef(null)
  const analyserRef = useRef(null)
  const recorderRef = useRef(null)
  const chunksRef = useRef([])
  const vadStateRef = useRef(null)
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
    if (sourceNodeRef.current) {
      try {
        sourceNodeRef.current.disconnect()
      } catch {
        // ignore
      }
      sourceNodeRef.current = null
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
      sourceNodeRef.current = source
      analyserRef.current = analyser
    }
    return stream
  }, [])

  const stopAndTranscribe = useCallback(
    ({ fromManualStop = false, utteranceMs = 0 } = {}) => {
      const activeRec = recorderRef.current
      if (!activeRec || activeRec.state !== 'recording') return
      clearTimers()
      updateState('transcribing')
      activeRec.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: activeRec.mimeType || 'audio/webm' })
        chunksRef.current = []
        if (!blob.size) {
          if (fromManualStop || utteranceMs >= 1200) {
            setVoiceErrorCode('empty_audio')
            updateState('error')
          } else if (continuousRef.current) {
            startListening()
          } else {
            updateState('idle')
          }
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
            if (fromManualStop || utteranceMs >= 1500) {
              setVoiceErrorCode('empty_audio')
              updateState('error')
            } else if (continuousRef.current) {
              startListening()
            } else {
              updateState('idle')
            }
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
          } else {
            setVoiceErrorCode('stt_failed')
            updateState('error')
          }
        }
      }
      activeRec.stop()
    },
    // startListening is assigned right below and accessed asynchronously inside onstop
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [clearTimers, pauseListening, updateState],
  )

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
      rec.start(250)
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

    const analyser = analyserRef.current
    const buf = analyser ? new Float32Array(analyser.fftSize) : null
    const vad = createVadState(performance.now())
    vadStateRef.current = vad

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

      // Push-to-talk mode: animate level bars and enforce max duration cutoff, wait for tap to submit.
      if (!continuousRef.current) {
        if (rms >= VAD_CONFIG.MIN_LEVEL * 0.7) vad.hadSpeechSignal = true
        if (now - vad.startedAt >= VAD_CONFIG.MAX_UTTERANCE_MS) {
          stopAndTranscribe({ fromManualStop: true, utteranceMs: now - vad.startedAt })
        }
        return
      }

      const { action, threshold, utteranceMs } = stepVad(vad, stateRef.current, rms, now, VAD_CONFIG)

      if (isDebugRef.current) {
        setDebugStats({
          rms: Number(rms.toFixed(4)),
          floor: Number(vad.floor.toFixed(4)),
          threshold: Number(threshold.toFixed(4)),
        })
      }

      if (action === 'start_hearing') {
        updateState('hearing')
        return
      }
      if (action === 'idle_timeout') {
        pauseListening('idle_timeout')
        return
      }
      if (action === 'ignore_short') {
        const activeRec = recorderRef.current
        if (!activeRec || activeRec.state !== 'recording') return
        activeRec.onstop = () => {
          if (stateRef.current === 'listening') startRecorder()
        }
        updateState('listening')
        activeRec.stop()
        return
      }
      if (action === 'stop_and_transcribe') {
        stopAndTranscribe({ fromManualStop: false, utteranceMs })
      }
    }, VAD_CONFIG.RMS_INTERVAL_MS)
  }, [clearTimers, ensureMicStream, pauseListening, stopAndTranscribe, stopAudio, stopStream, updateState])

  const finishPushToTalk = useCallback(() => {
    stopAndTranscribe({ fromManualStop: true })
  }, [stopAndTranscribe])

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
      if (!continuousRef.current || st === 'hearing' || vadStateRef.current?.hadSpeechSignal) {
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
