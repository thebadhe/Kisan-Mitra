import { useCallback, useEffect, useRef, useState } from 'react'
import { transcribeAudio } from '../services/api.js'

const formats = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm']
const recordingLimitMs = 25000
const sizeLimit = 8 * 1024 * 1024

function stopTracks(stream) {
  stream?.getTracks().forEach(track => track.stop())
}

function micError(error) {
  if (['NotAllowedError', 'SecurityError'].includes(error.name)) return 'denied'
  if (['NotFoundError', 'NotReadableError'].includes(error.name)) return 'noMic'
  if (error.name === 'NotSupportedError') return 'unsupported_audio'
  return error.code || 'speech'
}

export default function useRecorder() {
  const active = useRef(null)
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState('')
  const restriction = !window.isSecureContext ? 'insecure'
    : !window.MediaRecorder || !navigator.mediaDevices?.getUserMedia ? 'recorderUnsupported' : ''

  const release = useCallback(run => {
    if (active.current !== run) return false
    active.current = null
    clearTimeout(run.timer)
    stopTracks(run.stream)
    setStatus('idle')
    return true
  }, [])

  const cancel = useCallback(() => {
    const run = active.current
    if (!run) return
    release(run)
    run.controller.abort()
    if (run.recorder?.state === 'recording') run.recorder.stop()
  }, [release])

  useEffect(() => cancel, [cancel])

  const toggle = useCallback(async (language, timeout, onTranscript) => {
    if (active.current) {
      const existing = active.current
      if (existing.recorder?.state === 'recording') existing.recorder.stop()
      else if (!existing.recorder) cancel()
      return
    }
    if (restriction) return
    const run = { controller: new AbortController(), chunks: [], bytes: 0 }
    active.current = run
    setError('')
    setStatus('starting')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      if (active.current !== run) {
        stopTracks(stream)
        return
      }
      run.stream = stream
      const mimeType = formats.find(format => MediaRecorder.isTypeSupported(format))
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : {})
      run.recorder = recorder
      recorder.ondataavailable = ({ data }) => {
        if (active.current !== run || !data.size) return
        run.bytes += data.size
        if (run.bytes > sizeLimit) {
          cancel()
          setError('audio_too_large')
        } else {
          run.chunks.push(data)
        }
      }
      recorder.onerror = event => {
        if (release(run)) setError(micError(event.error || {}))
      }
      recorder.onstop = async () => {
        if (active.current !== run) return
        stopTracks(stream)
        clearTimeout(run.timer)
        if (!run.bytes) {
          release(run)
          setError('empty')
          return
        }
        const type = recorder.mimeType || run.chunks[0].type
        if (!type.startsWith('audio/')) {
          release(run)
          setError('unsupported_audio')
          return
        }
        const audio = new Blob(run.chunks, { type })
        run.chunks = []
        setStatus('transcribing')
        run.timer = setTimeout(() => run.controller.abort(), timeout + 5000)
        try {
          const result = await transcribeAudio(audio, language, run.controller.signal)
          if (!release(run)) return
          if (result.transcript.trim()) onTranscript(result.transcript, result.needs_clarification)
          else setError('empty')
        } catch (failure) {
          if (release(run)) setError(failure.code || (run.controller.signal.aborted ? 'ai_timeout' : 'server'))
        }
      }
      recorder.start(250)
      setStatus('listening')
      run.timer = setTimeout(() => {
        if (recorder.state === 'recording') recorder.stop()
      }, recordingLimitMs)
    } catch (failure) {
      if (release(run)) setError(micError(failure))
    }
  }, [cancel, release, restriction])

  return { status, error, restriction, toggle, cancel, clearError: () => setError('') }
}
