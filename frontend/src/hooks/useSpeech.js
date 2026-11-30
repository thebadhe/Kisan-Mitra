import { useCallback, useEffect, useRef, useState } from 'react'
import { synthesizeSpeech } from '../services/api.js'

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

function releaseAudio(remote) {
  if (!remote) return
  remote.controller.abort()
  if (remote.element) {
    remote.element.onended = null
    remote.element.onerror = null
    remote.element.pause()
    remote.element.removeAttribute('src')
    URL.revokeObjectURL(remote.url)
  }
}

export default function useSpeech(provider) {
  const [status, setStatus] = useState('idle')
  const [speaking, setSpeaking] = useState(false)
  const [micError, setMicError] = useState('')
  const [audioError, setAudioError] = useState('')
  const active = useRef(null)
  const utterance = useRef(null)
  const remote = useRef(null)
  const initialSpeech = useRef(false)
  const restriction = !window.isSecureContext ? 'insecure' : !Recognition ? 'unsupported' : ''

  const stopAudio = useCallback(() => {
    const item = remote.current
    remote.current = null
    releaseAudio(item)
    utterance.current = null
    synthesis?.cancel()
    setSpeaking(false)
    setAudioError('')
  }, [])

  const speakBrowser = useCallback((message, locale, quiet) => {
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
  }, [])

  const speak = useCallback((message, locale, quiet = false) => {
    if (active.current) return false
    stopAudio()
    if (provider !== 'gtts') return speakBrowser(message, locale, quiet)

    const item = { controller: new AbortController() }
    remote.current = item
    setSpeaking(true)
    const finish = () => {
      if (remote.current !== item) return false
      stopAudio()
      return true
    }
    const failure = () => {
      if (!finish()) return
      if (getVoice(locale)) speakBrowser(message, locale, quiet)
      else if (!quiet) setAudioError('onlinePlayback')
    }
    synthesizeSpeech(message, locale.split('-')[0], item.controller.signal).then(blob => {
      if (remote.current !== item) return
      item.element = new Audio()
      item.url = URL.createObjectURL(blob)
      item.element.src = item.url
      item.element.onended = finish
      item.element.onerror = failure
      return item.element.play()
    }).catch(failure)
    return true
  }, [provider, speakBrowser, stopAudio])

  const tryGreeting = useCallback((message, locale) => {
    if (provider !== 'browser-speech-synthesis' || initialSpeech.current || !getVoice(locale)) return
    initialSpeech.current = true
    speak(message, locale, true)
  }, [provider, speak])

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
    const item = remote.current
    remote.current = null
    releaseAudio(item)
    synthesis?.cancel()
  }, [])

  return { status, speaking, micError, audioError, restriction, toggleMic, abortListening,
    stopAudio, speak, tryGreeting, markInteracted, clearMicError: useCallback(() => setMicError(''), []) }
}
