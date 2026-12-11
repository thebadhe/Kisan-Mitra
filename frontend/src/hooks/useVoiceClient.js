import { useCallback, useEffect, useRef, useState } from 'react'
import { synthesizeSpeech, transcribeAudio } from '../services/api.js'

const MIME_TYPES = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm']
const MAX_RECORDING_MS = 25000

function splitSentences(text) {
  const parts = (text || '')
    .split(/(?<=[.।!?])\s+|\n+/)
    .map(s => s.trim())
    .filter(Boolean)
  return parts.length ? parts : text ? [text] : []
}

export default function useVoiceClient({ voiceLang, slowSpeech, onTranscriptReady }) {
  const [voiceState, setVoiceState] = useState('ready') // ready | recording | transcribing | review | error
  const [recordingSeconds, setRecordingSeconds] = useState(0)
  const [transcript, setTranscript] = useState('')
  const [audioState, setAudioState] = useState('idle') // idle | playing | paused

  const recRef = useRef(null)
  const ttsAbortRef = useRef(null)
  const audioElRef = useRef(null)
  const audioUrlRef = useRef('')
  const pausedRef = useRef(false)
  const onTranscriptRef = useRef(onTranscriptReady)
  onTranscriptRef.current = onTranscriptReady

  const stopAudio = useCallback(() => {
    ttsAbortRef.current?.abort()
    ttsAbortRef.current = null
    pausedRef.current = false
    if (audioElRef.current) {
      audioElRef.current.onended = null
      audioElRef.current.onerror = null
      audioElRef.current.pause()
      audioElRef.current.removeAttribute('src')
      audioElRef.current = null
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current)
      audioUrlRef.current = ''
    }
    setAudioState('idle')
  }, [])

  const stopRecording = useCallback(() => {
    const active = recRef.current
    if (!active) return
    clearInterval(active.secTimer)
    clearTimeout(active.maxTimer)
    if (active.recorder?.state === 'recording') {
      active.recorder.stop()
    }
  }, [])

  const cancelVoice = useCallback(() => {
    const active = recRef.current
    if (active) {
      recRef.current = null
      clearInterval(active.secTimer)
      clearTimeout(active.maxTimer)
      active.sttAbort?.abort()
      active.stream?.getTracks().forEach(t => t.stop())
      if (active.recorder?.state === 'recording') {
        active.recorder.onstop = null
        active.recorder.stop()
      }
    }
    setRecordingSeconds(0)
    setVoiceState('ready')
  }, [])

  useEffect(() => {
    return () => {
      cancelVoice()
      stopAudio()
    }
  }, [cancelVoice, stopAudio])

  const startRecording = useCallback(async () => {
    if (recRef.current) {
      stopRecording()
      return
    }
    stopAudio() // barge-in: stop TTS immediately when user taps mic
    setTranscript('')
    setRecordingSeconds(0)

    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setVoiceState('error')
      return
    }

    const run = { chunks: [], sttAbort: new AbortController() }
    recRef.current = run
    setVoiceState('recording')

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      if (recRef.current !== run) {
        stream.getTracks().forEach(t => t.stop())
        return
      }
      run.stream = stream
      const mimeType = MIME_TYPES.find(m => MediaRecorder.isTypeSupported(m))
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : {})
      run.recorder = recorder

      recorder.ondataavailable = e => {
        if (e.data?.size) run.chunks.push(e.data)
      }

      run.secTimer = setInterval(() => {
        setRecordingSeconds(s => s + 1)
      }, 1000)
      run.maxTimer = setTimeout(() => {
        if (recorder.state === 'recording') recorder.stop()
      }, MAX_RECORDING_MS)

      recorder.onstop = async () => {
        clearInterval(run.secTimer)
        clearTimeout(run.maxTimer)
        stream.getTracks().forEach(t => t.stop())
        if (recRef.current !== run) return

        const blob = new Blob(run.chunks, { type: recorder.mimeType || 'audio/webm' })
        if (!blob.size) {
          recRef.current = null
          setVoiceState('error')
          return
        }

        setVoiceState('transcribing')
        try {
          const res = await transcribeAudio(blob, voiceLang, run.sttAbort.signal)
          if (recRef.current !== run) return
          recRef.current = null
          const text = (res?.text || '').trim()
          if (!text) {
            setVoiceState('error')
            return
          }
          setTranscript(text)
          setVoiceState('review')
          onTranscriptRef.current?.(text)
        } catch {
          if (recRef.current === run) {
            recRef.current = null
            setVoiceState('error')
          }
        }
      }

      recorder.start()
    } catch {
      recRef.current = null
      setVoiceState('error')
    }
  }, [stopAudio, stopRecording, voiceLang])

  const pauseAudio = useCallback(() => {
    if (!audioElRef.current) return
    if (pausedRef.current) {
      pausedRef.current = false
      audioElRef.current.play().catch(() => {})
      setAudioState('playing')
    } else {
      pausedRef.current = true
      audioElRef.current.pause()
      setAudioState('paused')
    }
  }, [])

  const speakText = useCallback(
    async (text, langOverride, onDone) => {
      const sentences = splitSentences(text)
      if (!sentences.length) return

      stopAudio()
      const ctrl = new AbortController()
      ttsAbortRef.current = ctrl
      setAudioState('playing')

      const targetLang = langOverride || voiceLang
      try {
        let nextPromise = synthesizeSpeech(sentences[0], targetLang, null, ctrl.signal)
        for (let i = 0; i < sentences.length; i++) {
          if (ctrl.signal.aborted) return
          const { blob } = await nextPromise
          if (ctrl.signal.aborted) return
          nextPromise =
            i + 1 < sentences.length
              ? synthesizeSpeech(sentences[i + 1], targetLang, null, ctrl.signal)
              : null

          const url = URL.createObjectURL(blob)
          audioUrlRef.current = url
          const el = new Audio(url)
          el.playbackRate = slowSpeech ? 0.88 : 1.0
          audioElRef.current = el

          await new Promise((resolve, reject) => {
            el.onended = resolve
            el.onerror = () => reject(new Error('audio_playback_error'))
            el.play().catch(reject)
          })

          URL.revokeObjectURL(url)
          audioUrlRef.current = ''
          audioElRef.current = null
        }
        if (!ctrl.signal.aborted) {
          setAudioState('idle')
          onDone?.()
        }
      } catch {
        if (!ctrl.signal.aborted) {
          stopAudio()
        }
      }
    },
    [slowSpeech, stopAudio, voiceLang],
  )

  return {
    voiceState,
    setVoiceState,
    recordingSeconds,
    transcript,
    setTranscript,
    startRecording,
    stopRecording,
    cancelVoice,
    audioState,
    speakText,
    pauseAudio,
    stopAudio,
  }
}
