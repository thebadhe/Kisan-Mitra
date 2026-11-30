import { useCallback, useEffect, useRef, useState } from 'react'

const Recognition = window.SpeechRecognition ?? window.webkitSpeechRecognition
const synthesis = window.speechSynthesis
const minimumConfidence = 0.55

function getVoice(locale) {
  const wanted = locale.toLowerCase()
  const family = wanted.split('-')[0]
  const voices = synthesis?.getVoices() ?? []
  return voices.find(voice => voice.lang.toLowerCase() === wanted)
    ?? voices.find(voice => voice.lang.toLowerCase().split(/[-_]/)[0] === family)
}

function recognitionError(code) {
  if (code === 'not-allowed' || code === 'service-not-allowed') return 'denied'
  if (code === 'audio-capture') return 'noMic'
  if (code === 'network') return 'network'
  if (code === 'no-speech') return 'empty'
  return 'speech'
}

export default function useSpeech() {
  const [status, setStatus] = useState('idle')
  const [speaking, setSpeaking] = useState(false)
  const [micError, setMicError] = useState('')
  const [audioError, setAudioError] = useState('')
  const active = useRef(null)
  const utterance = useRef(null)
  const initialSpeech = useRef(false)
  const restriction = !window.isSecureContext ? 'insecure' : !Recognition ? 'unsupported' : ''

  const stopAudio = useCallback(() => {
    utterance.current = null
    synthesis?.cancel()
    setSpeaking(false)
    setAudioError('')
  }, [])

  const speak = useCallback((message, locale, quiet = false) => {
    if (active.current) return false
    stopAudio()
    const voice = getVoice(locale)
    if (!voice || !window.SpeechSynthesisUtterance) {
      if (!quiet) setAudioError('voice')
      return false
    }
    const item = new SpeechSynthesisUtterance(message)
    item.voice = voice
    item.lang = locale
    item.rate = 0.93
    utterance.current = item
    const ended = (error) => {
      if (utterance.current !== item) return
      utterance.current = null
      setSpeaking(false)
      if (error && !quiet) setAudioError('playback')
    }
    item.onend = () => ended(false)
    item.onerror = () => ended(true)
    try {
      setSpeaking(true)
      synthesis.speak(item)
      return true
    } catch {
      ended(true)
      return false
    }
  }, [stopAudio])

  const tryGreeting = useCallback((message, locale) => {
    if (initialSpeech.current || !getVoice(locale)) return
    initialSpeech.current = true
    speak(message, locale, true)
  }, [speak])

  const markInteracted = useCallback(() => { initialSpeech.current = true }, [])

  const abortListening = useCallback(() => {
    const current = active.current
    if (!current) return
    current.cancelled = true
    try {
      current.recognition.abort()
    } catch {
      current.finish()
    }
  }, [])

  const toggleMic = useCallback((locale, onTranscript) => {
    if (active.current) {
      if (!active.current.started) abortListening()
      else {
        try {
          active.current.recognition.stop()
        } catch {
          abortListening()
        }
      }
      return
    }
    if (restriction) return
    initialSpeech.current = true
    stopAudio()
    setMicError('')
    let recognition
    try {
      recognition = new Recognition()
    } catch {
      setMicError('speech')
      return
    }
    const capture = { recognition, cancelled: false, result: null, problem: null }
    active.current = capture
    setStatus('starting')
    recognition.lang = locale
    recognition.continuous = false
    recognition.interimResults = true

    capture.finish = () => {
      if (active.current !== capture) return
      active.current = null
      clearTimeout(capture.timeout)
      setStatus('idle')
      if (capture.cancelled) return
      if (capture.problem) {
        setMicError(capture.problem)
      } else if (capture.result?.text) {
        const { text, confidence } = capture.result
        onTranscript(text, !Number.isFinite(confidence) || confidence < minimumConfidence)
      } else {
        setMicError('empty')
      }
    }
    const armTimeout = (milliseconds) => {
      clearTimeout(capture.timeout)
      capture.timeout = setTimeout(() => {
        capture.problem = capture.result ? null : 'empty'
        try {
          recognition.abort()
        } finally {
          capture.finish()
        }
      }, milliseconds)
    }
    recognition.onstart = () => {
      if (active.current !== capture || capture.cancelled) return
      capture.started = true
      setStatus('listening')
      armTimeout(25000)
    }
    recognition.onresult = event => {
      if (active.current !== capture || capture.cancelled) return
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        if (!event.results[index].isFinal) continue
        const result = event.results[index][0]
        capture.result = { text: result.transcript.trim().slice(0, 600), confidence: result.confidence }
        break
      }
    }
    recognition.onerror = event => { capture.problem = recognitionError(event.error) }
    // The final result can arrive before the microphone stops. Submit only after onend.
    recognition.onend = capture.finish
    try {
      armTimeout(12000)
      recognition.start()
    } catch {
      capture.problem = 'speech'
      capture.finish()
    }
  }, [abortListening, restriction, stopAudio])

  useEffect(() => () => {
    const capture = active.current
    active.current = null
    if (capture) {
      clearTimeout(capture.timeout)
        try { capture.recognition.abort() } catch { /* Capture has already ended. */ }
    }
    utterance.current = null
    synthesis?.cancel()
  }, [])

  return { status, speaking, micError, audioError, restriction, toggleMic, abortListening,
    stopAudio, speak, tryGreeting, markInteracted, clearMicError: useCallback(() => setMicError(''), []) }
}
