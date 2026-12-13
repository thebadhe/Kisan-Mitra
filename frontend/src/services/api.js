import { USE_MOCK_ANSWERS, pickMockAnswer } from './mockAnswers.js'

async function api(path, options) {
  const response = await fetch(path, { credentials: 'include', ...options })
  if (response.ok) return response.json()
  const body = await response.json().catch(() => null)
  const error = new Error(body?.detail?.message || body?.detail || `HTTP ${response.status}`)
  error.status = response.status
  error.code = body?.detail?.code
  throw error
}

function jsonPost(path, body, signal) {
  return api(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
}

export function registerAccount({
  name,
  mobile,
  password,
  village = '',
  district = '',
  state = '',
  ui_language = 'en',
  voice_language = 'en',
}) {
  return jsonPost('/api/auth/register', {
    name,
    mobile,
    password,
    village,
    district,
    state,
    ui_language,
    voice_language,
  })
}

export function loginAccount({ mobile, password }) {
  return jsonPost('/api/auth/login', { mobile, password })
}

export function guestLogin(ui_language = 'en') {
  return jsonPost('/api/auth/guest', { ui_language })
}

export function logoutAccount() {
  return jsonPost('/api/auth/logout', {})
}

export function getMe(signal) {
  return api('/api/me', { signal })
}

export function getProfile(signal) {
  return api('/api/profile', { signal })
}

export function updateProfile(profile) {
  return api('/api/profile', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(profile),
  })
}

function buildAskForm({ text, voiceLang, conversationId, detail, image }) {
  const form = new FormData()
  form.append('text', text)
  form.append('voice_lang', voiceLang)
  if (conversationId) form.append('conversation_id', String(conversationId))
  if (detail) form.append('detail', 'true')
  if (image) form.append('image', image)
  return form
}

export function askOnce(payload, signal) {
  if (USE_MOCK_ANSWERS) {
    return Promise.resolve(pickMockAnswer(payload.text, payload.detail))
  }
  return api('/api/ask', {
    method: 'POST',
    body: buildAskForm(payload),
    signal,
  })
}

export async function askStream(payload, onEvent, signal) {
  if (USE_MOCK_ANSWERS) {
    onEvent('status', { tool: 'web_search', stage: 'started', label_key: 'tool_web_search' })
    await new Promise(r => setTimeout(r, 250))
    onEvent('answer', pickMockAnswer(payload.text, payload.detail))
    return
  }
  const response = await fetch('/api/ask/stream', {
    method: 'POST',
    credentials: 'include',
    body: buildAskForm(payload),
    signal,
  })
  if (!response.ok || !response.body) {
    const body = await response.json().catch(() => null)
    const error = new Error(body?.detail?.message || `HTTP ${response.status}`)
    error.status = response.status
    error.code = body?.detail?.code
    throw error
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const blocks = buffer.split(/\r?\n\r?\n/)
    buffer = blocks.pop() || ''

    for (const block of blocks) {
      let event = 'message'
      const dataLines = []
      for (const line of block.split(/\r?\n/)) {
        if (line.startsWith('event:')) event = line.slice(6).trim()
        else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim())
      }
      if (!dataLines.length) continue
      const parsed = JSON.parse(dataLines.join('\n'))
      onEvent(event, parsed)
    }
  }
}

export function transcribeAudio(audioBlob, lang, signal) {
  const form = new FormData()
  form.append('file', audioBlob, 'voice.webm')
  form.append('lang', lang)
  return api('/api/stt', { method: 'POST', body: form, signal })
}

export async function synthesizeSpeech(text, lang, speaker, signal) {
  const response = await fetch('/api/tts', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, lang, ...(speaker ? { speaker } : {}) }),
    signal,
  })
  if (!response.ok) throw new Error(`TTS failed (${response.status})`)
  return {
    blob: await response.blob(),
    engine: response.headers.get('X-TTS-Engine') || '',
  }
}

export function getDashboard(signal) {
  return api('/api/dashboard', { signal })
}

export function getSchemes(lang, signal) {
  return api(`/api/schemes?lang=${encodeURIComponent(lang || 'en')}`, { signal })
}

export function listConversations(signal) {
  return api('/api/conversations', { signal })
}

export function getConversation(id, signal) {
  return api(`/api/conversations/${id}`, { signal })
}

export function clearConversations() {
  return api('/api/conversations', { method: 'DELETE' })
}

export function listReminders(signal) {
  return api('/api/reminders', { signal })
}

export function createReminder(reminder) {
  return jsonPost('/api/reminders', reminder)
}

export function updateReminder(id, patch) {
  return api(`/api/reminders/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(patch),
  })
}

export function getHealth(signal) {
  return api('/api/health', { signal })
}
