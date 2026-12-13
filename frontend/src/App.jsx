import { useCallback, useEffect, useRef, useState } from 'react'
import ActiveAnswerScreen, { normalizeAnswerForView } from './components/ActiveAnswerScreen.jsx'
import HomeScreen from './components/HomeScreen.jsx'
import ProfileSettingsScreen from './components/ProfileSettingsScreen.jsx'
import SignInScreen from './components/SignInScreen.jsx'
import SignUpScreen from './components/SignUpScreen.jsx'
import useLiveVoice from './hooks/useLiveVoice.js'
import { LIVE_VOICE_COPY, mapApiError } from './locales/liveVoice.js'
import {
  askOnce,
  askStream,
  clearConversations,
  getConversation,
  getDashboard,
  getMe,
  listConversations,
  logoutAccount,
  updateProfile,
  updateReminder,
} from './services/api.js'

const WELCOME_TTS = {
  mr: name =>
    `नमस्कार${name ? ` ${name}` : ' शेतकरी मित्रांनो'}! मी किसान मित्र, तुमचा शेतीचा सोबती. ` +
    'मी तुम्हाला आजचे हवामान, बाजारातील ताजे भाव, पिकांवरील रोग आणि त्यावरचे उपाय, कोणते पीक घ्यावे, आणि सरकारी योजनांची माहिती देऊ शकतो. ' +
    'फक्त माइकचे बटण दाबा आणि मराठी, हिंदी किंवा इंग्रजीत तुमचा प्रश्न बोला. ' +
    'पिकावर रोग दिसत असेल, तर कॅमेऱ्याचे बटण दाबून फोटो पाठवा. ' +
    'चला, आज मी तुमची काय मदत करू?',
  hi: name =>
    `नमस्ते${name ? ` ${name}` : ' किसान भाइयों'}! मैं किसान मित्र हूँ, आपका खेती का साथी। ` +
    'मैं आपको आज का मौसम, मंडी के ताज़ा भाव, फसल की बीमारी और उसका इलाज, कौन सी फसल लगाएँ, और सरकारी योजनाओं की जानकारी दे सकता हूँ। ' +
    'बस माइक का बटन दबाइए और हिंदी, मराठी या अंग्रेज़ी में अपना सवाल बोलिए। ' +
    'फसल पर बीमारी दिखे, तो कैमरे का बटन दबाकर फोटो भेजिए। ' +
    'बताइए, आज मैं आपकी क्या मदद करूँ?',
  en: name =>
    `Namaskar${name ? ` ${name}` : ', farmer friends'}! I am Kisan Mitra, your farming companion. ` +
    "I can tell you today's weather, the latest mandi prices, crop diseases and their remedies, which crop to grow, and government schemes for farmers. " +
    'Just tap the mic button and ask your question in English, Hindi, or Marathi. ' +
    'If you see a disease on your crop, tap the camera button and send a photo. ' +
    'So, how can I help you today?',
}

const VALID_UI_LANGS = ['mr', 'hi', 'en']
const VALID_VOICE_LANGS = ['mr', 'hi', 'en', 'kn', 'ta', 'te', 'ml']

function welcomeText(lang, user) {
  const name = user && !user.is_guest ? (user.name || '').trim().split(/\s+/)[0] : ''
  return (WELCOME_TTS[lang] || WELCOME_TTS.en)(name)
}

function initialLang() {
  const saved = localStorage.getItem('km_ui_lang')
  return VALID_UI_LANGS.includes(saved) ? saved : 'en'
}

function initialVoiceLang() {
  const savedVoice = localStorage.getItem('km_voice_lang')
  if (VALID_VOICE_LANGS.includes(savedVoice)) return savedVoice
  return initialLang()
}

function initialChatMode() {
  const saved = localStorage.getItem('km_chat_mode')
  return saved === 'type' ? 'type' : 'voice'
}

function initialContinuous() {
  return localStorage.getItem('km_continuous_listening') !== 'false'
}

function hashForScreen(sc) {
  if (sc === 'home' || sc === 'loading') return window.location.pathname + window.location.search
  return `${window.location.pathname}${window.location.search}#${sc}`
}

export default function App() {
  const [lang, setLang] = useState(initialLang)
  const [voiceLang, setVoiceLang] = useState(initialVoiceLang)
  const [continuousListening, setContinuousListening] = useState(initialContinuous)
  const [chatMode, setChatMode] = useState(initialChatMode)
  const [user, setUser] = useState(null)
  const [screen, setScreen] = useState('loading')

  const [dashboard, setDashboard] = useState(null)
  const [dashboardLoading, setDashboardLoading] = useState(false)
  const [conversations, setConversations] = useState([])

  const [conversationId, setConversationId] = useState(null)
  const [messages, setMessages] = useState([])
  const [streamingTool, setStreamingTool] = useState('')
  const [isStreaming, setIsStreaming] = useState(false)
  const [errorBanner, setErrorBanner] = useState('')
  const [pendingPhoto, setPendingPhoto] = useState(null) // { file, url }

  const askAbortRef = useRef(null)
  const runAskRef = useRef(null)
  const screenRef = useRef(screen)
  const userRef = useRef(user)
  const messagesLenRef = useRef(0)
  const pendingPhotoRef = useRef(null)

  screenRef.current = screen
  userRef.current = user
  messagesLenRef.current = messages.length
  pendingPhotoRef.current = pendingPhoto

  const clearPendingPhoto = useCallback(() => {
    setPendingPhoto(prev => {
      if (prev?.url) URL.revokeObjectURL(prev.url)
      return null
    })
  }, [])

  const setPendingPhotoFile = useCallback(file => {
    setPendingPhoto(prev => {
      if (prev?.url) URL.revokeObjectURL(prev.url)
      return file ? { file, url: URL.createObjectURL(file) } : null
    })
  }, [])

  const navigateScreen = useCallback((nextScreen, { replace = false } = {}) => {
    setScreen(nextScreen)
    if (nextScreen === 'loading') return
    const url = hashForScreen(nextScreen)
    const state = { screen: nextScreen }
    if (replace) {
      window.history.replaceState(state, '', url)
    } else if (window.history.state?.screen !== nextScreen) {
      window.history.pushState(state, '', url)
    }
  }, [])

  const abortInFlightAsk = useCallback(() => {
    askAbortRef.current?.abort()
    askAbortRef.current = null
    setIsStreaming(false)
    setStreamingTool('')
  }, [])

  const voice = useLiveVoice({
    voiceLang,
    voiceGender: user?.profile?.voice_gender === 'male' ? 'male' : 'female',
    slowSpeech: Boolean(user?.profile?.slow_speech),
    continuousListening,
    onUtterance: text => {
      const attached = pendingPhotoRef.current?.file || null
      if (attached) clearPendingPhoto()
      runAskRef.current?.({ text, image: attached, source: 'voice' })
    },
    onAbortAsk: abortInFlightAsk,
  })

  // Handle browser / Android hardware Back button smoothly
  useEffect(() => {
    const onPopState = e => {
      const target = e.state?.screen || (window.location.hash || '').replace(/^#/, '') || 'home'
      const authed = Boolean(userRef.current?.name || userRef.current?.is_guest)
      if (!authed) {
        setScreen(target === 'signup' ? 'signup' : 'signin')
        return
      }
      if (target === 'profile') {
        setScreen('profile')
      } else if (target === 'chat' && messagesLenRef.current > 0) {
        setScreen('chat')
      } else {
        voice.resetToIdle()
        setScreen('home')
      }
    }
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [voice])

  useEffect(() => {
    document.documentElement.lang = lang
    localStorage.setItem('km_ui_lang', lang)
  }, [lang])

  useEffect(() => {
    localStorage.setItem('km_voice_lang', voiceLang)
  }, [voiceLang])

  useEffect(() => {
    localStorage.setItem('km_chat_mode', chatMode)
  }, [chatMode])

  useEffect(() => {
    localStorage.setItem('km_continuous_listening', String(continuousListening))
  }, [continuousListening])

  const refreshDashboard = useCallback(async signal => {
    setDashboardLoading(true)
    try {
      const data = await getDashboard(signal)
      setDashboard(data)
    } catch {
      // keep existing cached dashboard if refresh fails
    } finally {
      setDashboardLoading(false)
    }
  }, [])

  const refreshConversations = useCallback(async signal => {
    try {
      const data = await listConversations(signal)
      if (Array.isArray(data)) setConversations(data)
    } catch {
      // ignore
    }
  }, [])

  // Sync UI language AND Voice language together when top UI pill is clicked
  const handleLangChange = useCallback(nextLang => {
    if (!VALID_UI_LANGS.includes(nextLang)) return
    setLang(nextLang)
    setVoiceLang(nextLang)
    const curUser = userRef.current
    if (curUser?.profile) {
      const nextProfile = {
        ...curUser.profile,
        ui_language: nextLang,
        voice_language: nextLang,
      }
      setUser(prev => (prev ? { ...prev, profile: nextProfile } : prev))
      updateProfile(nextProfile).catch(() => {})
    }
  }, [])

  const handleVoiceLangChange = useCallback(nextVoiceLang => {
    if (!VALID_VOICE_LANGS.includes(nextVoiceLang)) return
    setVoiceLang(nextVoiceLang)
    const curUser = userRef.current
    if (curUser?.profile) {
      const nextProfile = { ...curUser.profile, voice_language: nextVoiceLang }
      setUser(prev => (prev ? { ...prev, profile: nextProfile } : prev))
      updateProfile(nextProfile).catch(() => {})
    }
  }, [])

  useEffect(() => {
    const ctrl = new AbortController()
    getMe(ctrl.signal)
      .then(me => {
        if (!me?.name && !me?.is_guest) {
          const initialAuth = window.location.hash === '#signup' ? 'signup' : 'signin'
          navigateScreen(initialAuth, { replace: true })
          return
        }
        setUser(me)
        if (me?.profile?.ui_language && VALID_UI_LANGS.includes(me.profile.ui_language)) {
          setLang(me.profile.ui_language)
        }
        if (me?.profile?.voice_language && VALID_VOICE_LANGS.includes(me.profile.voice_language)) {
          setVoiceLang(me.profile.voice_language)
        }
        const initialAuthed = window.location.hash === '#profile' ? 'profile' : 'home'
        navigateScreen(initialAuthed, { replace: true })
        refreshDashboard(ctrl.signal)
        refreshConversations(ctrl.signal)
      })
      .catch(() => navigateScreen('signin', { replace: true }))
    return () => ctrl.abort()
  }, [navigateScreen, refreshConversations, refreshDashboard])

  function handleAuthSuccess(me) {
    setUser(me)
    if (me?.profile?.ui_language && VALID_UI_LANGS.includes(me.profile.ui_language)) {
      setLang(me.profile.ui_language)
    }
    if (me?.profile?.voice_language && VALID_VOICE_LANGS.includes(me.profile.voice_language)) {
      setVoiceLang(me.profile.voice_language)
    }
    navigateScreen('home', { replace: true })
    refreshDashboard()
    refreshConversations()
  }

  function handleToggleWelcome() {
    if (voice.isWelcomePlaying) {
      voice.stopAudio()
      return
    }
    voice.speakText(welcomeText(lang, user), lang, {
      isWelcome: true,
      autoListenAfter: false,
    })
  }

  function playAnswer(answer, startIndex = 0, msgIdOverride = null) {
    const norm = normalizeAnswerForView(answer)
    if (!norm || !norm.speech.length) {
      if (continuousListening && voice.isVoiceSessionActive()) voice.startListening()
      else voice.setVoiceState('idle')
      return
    }
    voice.speakSegments(norm.speech, norm.language || voiceLang, {
      messageId: msgIdOverride ?? norm.message_id ?? null,
      startIndex,
      autoListenAfter: true,
    })
  }

  async function runAsk({ text, displayText, image, detail = false, source = 'prompt', forceSpeak = false }) {
    askAbortRef.current?.abort()
    voice.stopAudio()
    const ctrl = new AbortController()
    askAbortRef.current = ctrl

    if (source === 'voice') {
      setChatMode('voice')
      voice.activateVoiceSession()
    } else if (source === 'type') {
      setChatMode('type')
      voice.deactivateVoiceSession()
    } else if (source === 'voice_action') {
      setChatMode('voice')
      voice.activateVoiceSession()
    }

    const localPreviewUrl = image ? URL.createObjectURL(image) : null

    setErrorBanner('')
    navigateScreen('chat')
    setMessages(prev => [
      ...prev,
      {
        role: 'user',
        text: displayText || text,
        rawQuery: text,
        viaVoice: source === 'voice',
        imageUrl: localPreviewUrl,
      },
    ])
    setIsStreaming(true)
    setStreamingTool(image ? 'analyze_photo' : 'writing')
    voice.setVoiceState('thinking')

    const autoRead = forceSpeak || user?.profile?.auto_read !== false
    const onAnswerReady = data => {
      if (data.conversation_id) setConversationId(data.conversation_id)
      setMessages(prev => {
        const next = [...prev]
        if (localPreviewUrl && data.image_url) {
          for (let i = next.length - 1; i >= 0; i--) {
            if (next[i]?.role === 'user' && next[i]?.imageUrl === localPreviewUrl) {
              next[i] = { ...next[i], imageUrl: data.image_url }
              URL.revokeObjectURL(localPreviewUrl)
              break
            }
          }
        }
        next.push({ role: 'assistant', answer: data })
        return next
      })
      refreshConversations()
      if (Array.isArray(data.tools_used) && data.tools_used.includes('reminder')) {
        refreshDashboard()
      }
      if (autoRead) {
        playAnswer(data)
      } else if (continuousListening && voice.isVoiceSessionActive()) {
        voice.startListening()
      } else {
        voice.setVoiceState('idle')
      }
    }

    let gotAnswer = false
    try {
      await askStream(
        { text, voiceLang, conversationId, detail, image },
        (event, data) => {
          if (event === 'status' && data) {
            setStreamingTool(data.tool || data.label_key || data.stage || 'writing')
          } else if (event === 'answer' && data) {
            gotAnswer = true
            onAnswerReady(data)
          } else if (event === 'error' && data) {
            setErrorBanner(mapApiError(data, lang))
            voice.setVoiceState(
              continuousListening && voice.isVoiceSessionActive() ? 'paused' : 'idle',
            )
          }
        },
        ctrl.signal,
      )
      if (!gotAnswer && !ctrl.signal.aborted) {
        const res = await askOnce({ text, voiceLang, conversationId, detail, image }, ctrl.signal)
        onAnswerReady(res)
      }
    } catch (err) {
      if (!ctrl.signal.aborted) {
        setErrorBanner(mapApiError(err, lang))
        voice.setVoiceState(
          continuousListening && voice.isVoiceSessionActive() ? 'paused' : 'idle',
        )
      }
    } finally {
      if (askAbortRef.current === ctrl) {
        setIsStreaming(false)
        setStreamingTool('')
      }
    }
  }
  runAskRef.current = runAsk

  function handleTellMeMore(assistantMsgIdx) {
    let prevUserQuery = ''
    for (let i = assistantMsgIdx - 1; i >= 0; i--) {
      if (messages[i]?.role === 'user') {
        prevUserQuery = messages[i].rawQuery || messages[i].text
        break
      }
    }
    if (!prevUserQuery) return
    const lv = LIVE_VOICE_COPY[lang] || LIVE_VOICE_COPY.en
    runAsk({
      text: prevUserQuery,
      displayText: lv.answerCard.tellMeMore,
      detail: true,
      source: chatMode === 'type' ? 'type' : 'voice_action',
    })
  }

  function handleChatModeChange(nextMode) {
    if (nextMode === chatMode) return
    if (nextMode === 'type') {
      voice.deactivateVoiceSession()
      voice.pauseListening('')
    } else if (nextMode === 'voice') {
      voice.activateVoiceSession()
    }
    setChatMode(nextMode)
  }

  function handleNotRightSayAgain() {
    abortInFlightAsk()
    voice.stopAudio()
    voice.activateVoiceSession()
    voice.startListening()
  }

  async function handleToggleReminder(rem) {
    const nextDone = !rem.done
    setDashboard(prev =>
      prev && Array.isArray(prev.reminders)
        ? {
            ...prev,
            reminders: prev.reminders.map(r => (r.id === rem.id ? { ...r, done: nextDone } : r)),
          }
        : prev,
    )
    await updateReminder(rem.id, { done: nextDone }).catch(() => {})
  }

  async function handleClearConversations() {
    await clearConversations().catch(() => {})
    setConversations([])
    setConversationId(null)
    setMessages([])
  }

  async function openSavedConversation(id) {
    try {
      const rows = await getConversation(id)
      loadConversationObject(rows, id)
    } catch {
      // ignore
    }
  }

  function loadConversationObject(convOrRows, id) {
    if (!convOrRows) return
    voice.resetToIdle()
    const rows = Array.isArray(convOrRows) ? convOrRows : convOrRows.messages || []
    setConversationId(id ?? convOrRows.id ?? null)
    const mapped = rows.map(m =>
      m.role === 'user'
        ? {
            role: 'user',
            text: m.text,
            rawQuery: m.text,
            viaVoice: false,
            imageUrl: m.image_url || null,
          }
        : { role: 'assistant', answer: m.answer || m },
    )
    setMessages(mapped)
    setErrorBanner('')
    navigateScreen('chat')
  }

  function startNewQuestion() {
    abortInFlightAsk()
    voice.resetToIdle()
    clearPendingPhoto()
    setConversationId(null)
    setMessages([])
    setErrorBanner('')
    navigateScreen('home')
  }

  async function handleLogout() {
    abortInFlightAsk()
    voice.resetToIdle({ deactivateSession: true })
    clearPendingPhoto()
    await logoutAccount().catch(() => {})
    setUser(null)
    setDashboard(null)
    setConversations([])
    setConversationId(null)
    setMessages([])
    navigateScreen('signin', { replace: true })
  }

  if (screen === 'loading') {
    return (
      <div className="min-h-screen grid place-items-center bg-light-surface text-light-on-surface font-body text-body-lg">
        {lang === 'en' ? 'Kisan Mitra...' : 'किसान मित्र...'}
      </div>
    )
  }

  if (screen === 'signin') {
    return (
      <SignInScreen
        lang={lang}
        onLangChange={handleLangChange}
        onSuccess={handleAuthSuccess}
        onGoSignUp={() => navigateScreen('signup')}
      />
    )
  }

  if (screen === 'signup') {
    return (
      <SignUpScreen
        lang={lang}
        voiceLang={voiceLang}
        onLangChange={handleLangChange}
        onSuccess={handleAuthSuccess}
        onGoSignIn={() => navigateScreen('signin')}
      />
    )
  }

  if (screen === 'profile') {
    return (
      <ProfileSettingsScreen
        lang={lang}
        onLangChange={handleLangChange}
        voiceLang={voiceLang}
        onVoiceLangChange={handleVoiceLangChange}
        continuousListening={continuousListening}
        onContinuousListeningChange={setContinuousListening}
        user={user}
        onUserUpdate={setUser}
        onProfileSaved={() => refreshDashboard()}
        onClearConversations={handleClearConversations}
        onBack={() => navigateScreen(messages.length ? 'chat' : 'home')}
        onGoSignUp={() => navigateScreen('signup')}
        onLogout={handleLogout}
      />
    )
  }

  if (screen === 'chat') {
    return (
      <ActiveAnswerScreen
        lang={lang}
        onLangChange={handleLangChange}
        voiceLang={voiceLang}
        onVoiceLangChange={handleVoiceLangChange}
        continuousListening={continuousListening}
        user={user}
        dashboard={dashboard}
        dashboardLoading={dashboardLoading}
        conversations={conversations}
        onToggleReminder={handleToggleReminder}
        messages={messages}
        streamingTool={streamingTool}
        isStreaming={isStreaming}
        errorBanner={errorBanner}
        onNewQuestion={startNewQuestion}
        onSendFollowUp={runAsk}
        onTellMeMore={handleTellMeMore}
        onSelectConversation={loadConversationObject}
        onOpenProfile={() => navigateScreen('profile')}
        onPlayAnswer={playAnswer}
        onSpeakSegments={voice.speakSegments}
        onPauseAudio={voice.pauseAudio}
        onStopAudio={voice.stopAudio}
        activeSpeechKey={voice.activeSpeechKey}
        activeMessageId={voice.activeMessageId}
        isAudioPaused={voice.isAudioPaused}
        voiceState={voice.voiceState}
        voiceErrorCode={voice.voiceErrorCode}
        elapsedSeconds={voice.elapsedSeconds}
        level={voice.level}
        debugStats={voice.debugStats}
        isDebug={voice.isDebug}
        onPrimaryVoiceTap={voice.handlePrimaryTap}
        onNotRightSayAgain={handleNotRightSayAgain}
        chatMode={chatMode}
        onChatModeChange={handleChatModeChange}
        pendingPhoto={pendingPhoto}
        onPhotoSelect={setPendingPhotoFile}
        onPhotoClear={clearPendingPhoto}
      />
    )
  }

  return (
    <HomeScreen
      lang={lang}
      onLangChange={handleLangChange}
      voiceLang={voiceLang}
      onVoiceLangChange={handleVoiceLangChange}
      continuousListening={continuousListening}
      onContinuousListeningChange={setContinuousListening}
      user={user}
      dashboard={dashboard}
      dashboardLoading={dashboardLoading}
      conversations={conversations}
      onClearConversations={handleClearConversations}
      onToggleReminder={handleToggleReminder}
      onOpenProfile={() => navigateScreen('profile')}
      onOpenConversation={openSavedConversation}
      onAsk={runAsk}
      voiceState={voice.voiceState}
      voiceErrorCode={voice.voiceErrorCode}
      recordingSeconds={voice.elapsedSeconds}
      level={voice.level}
      onPrimaryVoiceTap={voice.handlePrimaryTap}
      onCancelVoice={() => voice.resetToIdle({ deactivateSession: true })}
      onPlayWelcome={handleToggleWelcome}
      isWelcomePlaying={voice.isWelcomePlaying}
      onSpeakSegments={voice.speakSegments}
      onStopAudio={voice.stopAudio}
      activeSpeechKey={voice.activeSpeechKey}
      activeMessageId={voice.activeMessageId}
      pendingPhoto={pendingPhoto}
      onPhotoSelect={setPendingPhotoFile}
      onPhotoClear={clearPendingPhoto}
    />
  )
}
