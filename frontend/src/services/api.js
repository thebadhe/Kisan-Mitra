async function api(path, options) {
  const response = await fetch(path, options)
  if (response.ok) return response.json()
  const body = await response.json().catch(() => null)
  const error = new Error(`HTTP ${response.status}`)
  error.code = body?.detail?.code
  throw error
}

function post(path, body, signal) {
  return api(path, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body), signal,
  })
}

export function getCapabilities(signal) {
  return api('/api/capabilities', { signal })
}

export function transcribeAudio(audio, language, signal) {
  return api(`/api/transcribe?language=${language}`, {
    method: 'POST', headers: { 'Content-Type': audio.type }, body: audio, signal,
  })
}

export function sendQuestion(sessionId, language, message, signal) {
  return post('/api/chat', { session_id: sessionId, language, message }, signal)
}

export function resetSession(sessionId) {
  return post('/api/session/reset', { session_id: sessionId })
}

export function newSessionId() {
  if (crypto.randomUUID) return crypto.randomUUID()
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join('')
}
