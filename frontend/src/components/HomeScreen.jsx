import { useEffect, useRef, useState } from 'react'
import {
  ArrowRight,
  Camera,
  ChevronRight,
  CloudSun,
  Droplets,
  FlaskConical,
  History,
  Keyboard,
  Leaf,
  Mic,
  MicOff,
  RefreshCw,
  Send,
  Sprout,
  Square,
  Tractor,
  Trash2,
  TrendingUp,
  User,
  Volume2,
  Wifi,
  WifiOff,
  X,
} from 'lucide-react'
import { ScreenLanguageSwitch } from './BrandHeader.jsx'
import WeatherSummaryCard from './WeatherSummaryCard.jsx'
import SchemesCard from './SchemesCard.jsx'
import { LIVE_VOICE_COPY, PHOTO_DEFAULT_QUESTION, formatLocalDate, mapApiError } from '../locales/liveVoice.js'
import { resizePlantPhoto } from '../utils/imageResize.js'

export const VOICE_LANGS = [
  { code: 'mr', label: 'मराठी (Marathi)' },
  { code: 'hi', label: 'हिन्दी (Hindi)' },
  { code: 'en', label: 'English' },
  { code: 'kn', label: 'ಕನ್ನಡ (Kannada)' },
  { code: 'ta', label: 'தமிழ் (Tamil)' },
  { code: 'te', label: 'తెలుగు (Telugu)' },
  { code: 'ml', label: 'മലയാളം (Malayalam)' },
]

const COPY = {
  mr: {
    online: 'ऑनलाइन',
    offline: 'ऑफलाइन',
    slowBadge: 'आवाज वेग: हळू',
    guest: 'अतिथी',
    heroTitle: 'नमस्कार, शेतकरी मित्रांनो!',
    heroSub: 'तुमचा आवाज. तुमची भाषा. तुमचा शेतीचा साथीदार.',
    heroAlt: 'सकाळच्या उन्हातील हिरवे शेत',
    listenWelcome: 'स्वागत ऐका',
    stopWelcome: 'स्वागत थांबवा',
    voiceTitle: 'आवाजाने विचारा',
    voiceSub: 'बोलून किंवा लिहून शेतीविषयी मदत मिळवा',
    voiceLangLabel: 'बोलण्याची भाषा',
    handsFree: 'हँड्स-फ्री माइक',
    clearChats: 'संवाद मिटवा',
    confirmClear: 'सर्व मिटवायचे?',
    yesClear: 'होय',
    cancelClear: 'रद्द',
    pressToSpeak: 'बोलण्यासाठी दाबा',
    pressHint: 'मायक्रोफोन दाबा आणि तुमचा शेतीचा प्रश्न विचारा.',
    recording: 'रेकॉर्डिंग सुरू आहे',
    stop: 'थांबवा',
    transcribing: 'मजकूर तयार होत आहे...',
    transcribingSub: 'तुमचा आवाज शब्दांत रूपांतरित करत आहोत.',
    errTitle: 'आवाज स्पष्ट ओळखता आला नाही',
    errSub: 'पुन्हा बोला किंवा खाली टाइप करून विचारा.',
    tryAgain: 'पुन्हा प्रयत्न करा',
    typeInstead: 'लिहून विचारा',
    photoBtn: 'पिकाचा फोटो',
    photoRetake: 'पुन्हा काढा',
    photoReady: 'फोटो निवडला — बोला किंवा तपासा दाबा',
    diagnoseBtn: 'फोटो तपासा',
    removePhoto: 'फोटो काढा',
    photoErr: 'फोटो ४ MB पेक्षा लहान असावा.',
    inputPh: 'तुमचा प्रश्न लिहा...',
    send: 'पाठवा',
    samplesTitle: 'हे प्रश्न विचारून पहा',
    mandiSample: place => `आज ${place || 'जवळच्या'} बाजार समितीत प्रमुख पिकांचा भाव काय आहे?`,
    samples: [
      'माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत. काय करू?',
      'गव्हाच्या पिकाला पाणी कधी आणि किती द्यावे?',
      '__MANDI__',
      'पुढील ३ दिवसांत पावसाची शक्यता आहे का?',
      'कमी खर्चात या हंगामात चांगला नफा देणारे पीक कोणते?',
      'पीएम-किसान सन्मान निधीचा हप्ता कसा तपासावा?',
      'सोयाबीन किंवा हरभरा पिकावर अळी आली तर काय उपाय करावेत?',
      'कांदा साठवणूक करताना सड होऊ नये म्हणून काय काळजी घ्यावी?',
      'शेतीसाठी नवीन सरकारी अनुदान योजना कोणत्या आहेत?',
    ],
    topicsTitle: 'शेतीचे विषय',
    topicsSub: 'प्रश्न विचारण्यासाठी विषय निवडा.',
    topics: [
      { title: 'पीक रोग', sub: 'लक्षणे व उपाय', prompt: 'पिकावरील रोग व किडीबद्दल उपाय सांगा.', Icon: Leaf },
      { title: 'बाजारभाव', sub: 'आजचे मंडी दर', prompt: 'आजचे प्रमुख पिकांचे मंडी भाव सांगा.', Icon: TrendingUp },
      { title: 'सिंचन', sub: 'पाणी व्यवस्थापन', prompt: 'ठिबक सिंचनाने पाणी देण्याची योग्य वेळ कोणती?', Icon: Droplets },
      { title: 'खत', sub: 'मात्रा व वेळ', prompt: 'रब्बी पिकांसाठी सेंद्रिय आणि रासायनिक खत व्यवस्थापन सांगा.', Icon: FlaskConical },
    ],
    historyTitle: 'मागील संवाद',
    historyEmpty: 'अजून कोणताही संवाद नाही. वर प्रश्न विचारा!',
  },
  hi: {
    online: 'ऑनलाइन',
    offline: 'ऑफलाइन',
    slowBadge: 'आवाज गति: धीमी',
    guest: 'अतिथि',
    heroTitle: 'नमस्कार, किसान साथियों!',
    heroSub: 'आपकी आवाज। आपकी भाषा। आपका खेती का साथी।',
    heroAlt: 'सुबह की धूप में हरा-भरा खेत',
    listenWelcome: 'स्वागत सुनें',
    stopWelcome: 'स्वागत रोकें',
    voiceTitle: 'आवाज से पूछें',
    voiceSub: 'बोलकर या लिखकर खेती की मदद पाएं',
    voiceLangLabel: 'बोलने की भाषा',
    handsFree: 'हैंड्स-फ्री माइक',
    clearChats: 'चैट मिटाएं',
    confirmClear: 'सभी चैट मिटाएं?',
    yesClear: 'हाँ',
    cancelClear: 'रद्द',
    pressToSpeak: 'बोलने के लिए दबाएं',
    pressHint: 'माइक्रोफोन दबाएं और अपना खेती का सवाल पूछें।',
    recording: 'रिकॉर्डिंग चालू है',
    stop: 'रोकें',
    transcribing: 'लिखावट बन रही है...',
    transcribingSub: 'आपकी आवाज को शब्दों में बदल रहे हैं।',
    errTitle: 'आवाज स्पष्ट नहीं सुनी गई',
    errSub: 'फिर से बोलें या नीचे लिखकर पूछें।',
    tryAgain: 'फिर कोशिश करें',
    typeInstead: 'लिखकर पूछें',
    photoBtn: 'फसल की फोटो',
    photoRetake: 'दोबारा चुनें',
    photoReady: 'फोटो चुनी गई — बोलें या जांचें दबाएं',
    diagnoseBtn: 'फोटो जांचें',
    removePhoto: 'फोटो हटाएं',
    photoErr: 'फोटो 4 MB से छोटी होनी चाहिए।',
    inputPh: 'अपना सवाल लिखें...',
    send: 'भेजें',
    samplesTitle: 'ये सवाल पूछकर देखें',
    mandiSample: place => `आज ${place || 'नजदीकी'} मंडी में प्रमुख फसलों का भाव क्या है?`,
    samples: [
      'मेरे टमाटर के पत्तों पर पीले धब्बे पड़ रहे हैं। क्या करूं?',
      'गेहूं की फसल को पानी कब और कितना देना चाहिए?',
      '__MANDI__',
      'अगले 3 दिनों में बारिश की संभावना क्या है?',
      'कम लागत में इस सीजन में अच्छा मुनाफा देने वाली फसल कौन सी है?',
      'पीएम-किसान सम्मान निधि की किस्त कैसे जांचें?',
      'सरसों या चने की फसल में कीट लगने पर क्या उपाय करें?',
      'प्याज या आलू के भंडारण में सड़न से कैसे बचाएं?',
      'किसानों के लिए नई सरकारी सब्सिडी योजनाएं कौन सी हैं?',
    ],
    topicsTitle: 'खेती के विषय',
    topicsSub: 'सवाल पूछने के लिए विषय चुनें।',
    topics: [
      { title: 'फसल रोग', sub: 'लक्षण और उपाय', prompt: 'फसल के रोग और कीट का उपाय बताएं।', Icon: Leaf },
      { title: 'मंडी भाव', sub: 'आज के ताजा भाव', prompt: 'आज के प्रमुख फसलों के मंडी भाव बताएं।', Icon: TrendingUp },
      { title: 'सिंचाई', sub: 'पानी प्रबंधन', prompt: 'ड्रिप सिंचाई से पानी देने का सही समय क्या है?', Icon: Droplets },
      { title: 'खाद', sub: 'मात्रा और समय', prompt: 'रबी फसलों के लिए जैविक और रासायनिक खाद प्रबंधन बताएं।', Icon: FlaskConical },
    ],
    historyTitle: 'पिछली बातचीत',
    historyEmpty: 'अभी कोई बातचीत नहीं है। ऊपर सवाल पूछें!',
  },
  en: {
    online: 'Online',
    offline: 'Offline',
    slowBadge: 'Speech: Slow',
    guest: 'Guest',
    heroTitle: 'Namaskar, Farmer Friends!',
    heroSub: 'Your voice. Your language. Your farming companion.',
    heroAlt: 'Green farmland in morning sun',
    listenWelcome: 'Listen to Welcome',
    stopWelcome: 'Stop Welcome',
    voiceTitle: 'Ask by Voice',
    voiceSub: 'Speak or type to get farming guidance',
    voiceLangLabel: 'Voice Language',
    handsFree: 'Hands-free mic',
    clearChats: 'Clear chats',
    confirmClear: 'Clear all chats?',
    yesClear: 'Yes, clear',
    cancelClear: 'Cancel',
    pressToSpeak: 'Tap to Speak',
    pressHint: 'Tap the microphone and ask your farming question.',
    recording: 'Recording',
    stop: 'Stop',
    transcribing: 'Transcribing...',
    transcribingSub: 'Converting your voice into text.',
    errTitle: 'Could not hear clearly',
    errSub: 'Try speaking again or type your question below.',
    tryAgain: 'Try again',
    typeInstead: 'Type instead',
    photoBtn: 'Plant photo',
    photoRetake: 'Change',
    photoReady: 'Photo ready — speak or tap Diagnose',
    diagnoseBtn: 'Diagnose Photo',
    removePhoto: 'Remove photo',
    photoErr: 'Photo must be under 4 MB.',
    inputPh: 'Type your question...',
    send: 'Send',
    samplesTitle: 'Try asking these',
    mandiSample: place => `What are today’s mandi crop prices in ${place || 'my district'}?`,
    samples: [
      'My tomato leaves have yellow spots. What should I do?',
      'When and how much water does wheat crop need?',
      '__MANDI__',
      'What is the rainfall forecast for the next 3 days?',
      'Which low-cost crop gives good profit in this season?',
      'How can I check PM-KISAN installment status?',
      'How do I control pests in chickpea or soybean safely?',
      'How to store harvested onions or potatoes to prevent rotting?',
      'What new government subsidy schemes are available for farmers?',
    ],
    topicsTitle: 'Farming Topics',
    topicsSub: 'Pick a topic to start asking.',
    topics: [
      { title: 'Crop Disease', sub: 'Symptoms & care', prompt: 'Tell me how to treat crop pests and leaf spots.', Icon: Leaf },
      { title: 'Market Prices', sub: 'Today’s mandi rates', prompt: 'Tell me today’s mandi prices for major crops in my area.', Icon: TrendingUp },
      { title: 'Irrigation', sub: 'Water schedule', prompt: 'What is the best time for drip irrigation?', Icon: Droplets },
      { title: 'Fertilizer', sub: 'Dose & timing', prompt: 'Tell me organic and balanced fertilizer practices for winter crops.', Icon: FlaskConical },
    ],
    historyTitle: 'Recent Chats',
    historyEmpty: 'No chats yet. Ask a question above!',
  },
}

export default function HomeScreen({
  lang,
  onLangChange,
  voiceLang,
  onVoiceLangChange,
  continuousListening,
  onContinuousListeningChange,
  user,
  dashboard,
  dashboardLoading = false,
  conversations = [],
  onClearConversations,
  onToggleReminder,
  onOpenProfile,
  onOpenConversation,
  onAsk,
  voiceState = 'idle',
  voiceErrorCode = '',
  recordingSeconds = 0,
  level = 0,
  onPrimaryVoiceTap,
  onCancelVoice,
  onPlayWelcome,
  isWelcomePlaying = false,
  onSpeakSegments,
  onStopAudio,
  activeSpeechKey = null,
  activeMessageId = null,
  pendingPhoto = null,
  onPhotoSelect,
  onPhotoClear,
}) {
  const t = COPY[lang] || COPY.en
  const lv = LIVE_VOICE_COPY[lang] || LIVE_VOICE_COPY.en
  const [online, setOnline] = useState(navigator.onLine)
  const [questionText, setQuestionText] = useState('')
  const [localPhotoFile, setLocalPhotoFile] = useState(null)
  const [localPhotoUrl, setLocalPhotoUrl] = useState('')
  const [photoError, setPhotoError] = useState('')
  const photoFile = pendingPhoto ? pendingPhoto.file : localPhotoFile
  const photoUrl = pendingPhoto ? pendingPhoto.url : localPhotoUrl
  const [confirmingClear, setConfirmingClear] = useState(false)
  const [sampleOffset] = useState(() => {
    const prev = Number(sessionStorage.getItem('km_sample_offset') || 0)
    const next = prev + 3
    sessionStorage.setItem('km_sample_offset', String(next))
    return (prev + Math.floor(Date.now() / 3600000) * 3) % 9
  })

  const userPlace = user?.profile?.district || user?.profile?.village || user?.profile?.state || ''
  const resolvedSamples = t.samples.map(s => (s === '__MANDI__' ? t.mandiSample(userPlace) : s))
  const visibleSamples = Array.from(
    { length: 3 },
    (_, i) => resolvedSamples[(sampleOffset + i) % resolvedSamples.length],
  )
  const fileInputRef = useRef(null)
  const textInputRef = useRef(null)

  useEffect(() => {
    const onUp = () => setOnline(true)
    const onDown = () => setOnline(false)
    window.addEventListener('online', onUp)
    window.addEventListener('offline', onDown)
    return () => {
      window.removeEventListener('online', onUp)
      window.removeEventListener('offline', onDown)
    }
  }, [])

  useEffect(() => {
    return () => {
      if (localPhotoUrl) URL.revokeObjectURL(localPhotoUrl)
    }
  }, [localPhotoUrl])

  async function handlePhotoPick(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setPhotoError('')
    try {
      const resized = await resizePlantPhoto(file)
      if (onPhotoSelect) {
        onPhotoSelect(resized)
      } else {
        if (localPhotoUrl) URL.revokeObjectURL(localPhotoUrl)
        setLocalPhotoFile(resized)
        setLocalPhotoUrl(URL.createObjectURL(resized))
      }
    } catch {
      setPhotoError(t.photoErr)
    }
  }

  function clearPhoto() {
    if (onPhotoClear) {
      onPhotoClear()
    } else {
      if (localPhotoUrl) URL.revokeObjectURL(localPhotoUrl)
      setLocalPhotoFile(null)
      setLocalPhotoUrl('')
    }
    setPhotoError('')
  }

  function submitText(text, forcedSource = null) {
    const clean = text.trim()
    if (!clean && !photoFile) return
    const fallbackPhotoQ = PHOTO_DEFAULT_QUESTION[voiceLang] || PHOTO_DEFAULT_QUESTION.en
    const src = forcedSource || (clean ? 'type' : 'voice_action')
    onAsk({ text: clean || fallbackPhotoQ, image: photoFile, source: src })
    setQuestionText('')
    clearPhoto()
  }

  async function confirmClearHistory() {
    setConfirmingClear(false)
    await onClearConversations?.()
  }

  const mm = String(Math.floor(recordingSeconds / 60)).padStart(2, '0')
  const ss = String(recordingSeconds % 60).padStart(2, '0')
  const canSend = Boolean(questionText.trim() || photoFile)
  const isSlowSpeech = Boolean(user?.profile?.slow_speech)
  const displayName = user?.is_guest ? t.guest : user?.name || t.guest

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface overflow-x-clip">
      <header className="w-full bg-light-surface-container-lowest border-b border-light-outline-variant/40 sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-3 sm:px-gutter-md md:px-page-margin py-2 sm:py-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 sm:gap-3 min-w-0">
            <span className="w-9 h-9 sm:w-11 sm:h-11 rounded-md bg-light-primary text-light-on-primary grid place-items-center shadow-sm shrink-0">
              <Sprout className="w-5 h-5 sm:w-6 sm:h-6" aria-hidden="true" />
            </span>
            <div className="flex flex-col min-w-0">
              <span className="font-body text-base sm:text-headline-md font-bold text-light-on-surface leading-tight whitespace-nowrap">
                {lang === 'en' ? 'Kisan Mitra' : 'किसान मित्र'}
              </span>
              <span className="hidden sm:block font-mono text-mono-sm text-light-on-surface-variant tracking-wider">
                {lang === 'en' ? 'FARMING ASSISTANT' : 'KISAN MITRA'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-1.5 sm:gap-2.5 shrink-0">
            <div
              className={`hidden md:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full ${
                online
                  ? 'bg-light-surface-variant text-light-primary'
                  : 'bg-light-error-container text-light-on-error-container'
              }`}
            >
              {online ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
              <span className="font-body text-label-sm">{online ? t.online : t.offline}</span>
            </div>

            {isSlowSpeech && (
              <div className="hidden lg:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-light-secondary-container text-light-on-secondary-container">
                <Volume2 className="w-4 h-4" aria-hidden="true" />
                <span className="font-body text-label-sm">{t.slowBadge}</span>
              </div>
            )}

            <ScreenLanguageSwitch lang={lang} onChange={onLangChange} compact />

            <button
              type="button"
              onClick={onOpenProfile}
              aria-label={displayName}
              className="inline-flex items-center gap-2 min-h-10 sm:min-h-11 px-1.5 sm:pl-2 sm:pr-3.5 rounded-full bg-light-surface-container-low hover:bg-light-surface-variant text-light-on-surface border border-light-outline-variant/40 transition-colors"
            >
              <span className="w-7 h-7 sm:w-8 sm:h-8 rounded-full bg-light-primary text-light-on-primary grid place-items-center shrink-0">
                <User className="w-4 h-4" />
              </span>
              <span className="hidden sm:inline font-body text-label-sm truncate max-w-[115px]">
                {displayName}
              </span>
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 w-full max-w-7xl mx-auto px-3 sm:px-gutter-md md:px-page-margin py-3 sm:py-gutter-lg">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-gutter-lg items-start">
          {/* Left 7 Columns — sticky on desktop so scrolling right-side schemes/chats never leaves a blank void */}
          <section className="lg:col-span-7 flex flex-col gap-4 sm:gap-gutter-lg lg:sticky lg:top-[min(84px,calc(100vh-900px))]">
            {/* Warm Welcome Card — compact single row on mobile so Mic CTA sits 100% above the fold */}
            <article className="bg-light-surface-container-lowest rounded-xl shadow-sm border border-light-outline-variant/30 overflow-hidden grid grid-cols-1 md:grid-cols-12 items-stretch">
              <div className="md:col-span-7 p-4 sm:p-gutter-lg flex flex-col justify-between gap-3 sm:gap-gutter-md">
                <div className="flex flex-col gap-0.5 sm:gap-1">
                  <h1 className="font-headline text-headline-lg-mobile md:text-display-lg text-light-on-surface text-balance">
                    {t.heroTitle}
                  </h1>
                  <p className="font-body text-body-md sm:text-body-lg text-light-on-surface-variant text-pretty">
                    {t.heroSub}
                  </p>
                </div>
                <div>
                  <button
                    type="button"
                    aria-pressed={isWelcomePlaying}
                    onClick={onPlayWelcome}
                    className={`inline-flex items-center justify-center gap-2 min-h-11 sm:min-h-12 px-4 sm:px-5 py-2 rounded-full font-body text-label-lg transition-colors ${
                      isWelcomePlaying
                        ? 'bg-light-primary text-light-on-primary shadow-sm'
                        : 'bg-light-secondary-container text-light-on-secondary-container hover:bg-light-surface-container-high'
                    }`}
                  >
                    {isWelcomePlaying ? (
                      <>
                        <Square className="w-4 h-4 fill-current" aria-hidden="true" />
                        <span>{t.stopWelcome}</span>
                      </>
                    ) : (
                      <>
                        <Volume2 className="w-5 h-5" aria-hidden="true" />
                        <span>{t.listenWelcome}</span>
                      </>
                    )}
                  </button>
                </div>
              </div>
              <div className="hidden md:block md:col-span-5 min-h-[180px] relative">
                <img
                  src="/maharashtra-fields.jpg"
                  alt={t.heroAlt}
                  className="w-full h-full object-cover"
                />
              </div>
            </article>

            {/* Primary Voice & Text Assistant Card */}
            <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-lg shadow-sm border border-light-outline-variant/30 flex flex-col gap-3.5 sm:gap-gutter-md">
              <header className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-light-outline-variant/30">
                <div>
                  <h2 className="font-body text-title-md sm:text-headline-md text-light-on-surface">
                    {t.voiceTitle}
                  </h2>
                  <p className="font-body text-xs sm:text-label-sm text-light-on-surface-variant">
                    {t.voiceSub}
                  </p>
                </div>

                {/* Voice Language + Visual Toggle Switch for Hands-Free */}
                <div className="flex flex-wrap items-center gap-3">
                  <label htmlFor="home-voice-lang" className="flex items-center gap-1.5">
                    <span className="font-body text-xs sm:text-label-sm text-light-on-surface-variant">
                      {t.voiceLangLabel}:
                    </span>
                    <select
                      id="home-voice-lang"
                      name="voice_language"
                      value={voiceLang}
                      onChange={e => onVoiceLangChange(e.target.value)}
                      className="min-h-10 max-w-[155px] sm:max-w-none pl-2.5 sm:pl-3 py-1.5 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-label-sm text-light-on-surface truncate"
                    >
                      {VOICE_LANGS.map(v => (
                        <option key={v.code} value={v.code}>
                          {v.label}
                        </option>
                      ))}
                    </select>
                  </label>

                  <div className="inline-flex items-center gap-2">
                    <span
                      id="home-handsfree-label"
                      className="font-body text-xs sm:text-label-sm text-light-on-surface-variant"
                    >
                      {t.handsFree}
                    </span>
                    <button
                      type="button"
                      role="switch"
                      aria-checked={continuousListening}
                      aria-labelledby="home-handsfree-label"
                      onClick={() => onContinuousListeningChange(!continuousListening)}
                      className={`relative inline-flex h-7 w-12 shrink-0 items-center rounded-full p-0.5 transition-colors ${
                        continuousListening ? 'bg-light-primary' : 'bg-light-outline-variant'
                      }`}
                    >
                      <span
                        className={`inline-block h-6 w-6 rounded-full bg-light-surface-container-lowest shadow-xs transition-transform ${
                          continuousListening ? 'translate-x-5' : 'translate-x-0'
                        }`}
                      />
                    </button>
                  </div>
                </div>
              </header>

              {/* Central Voice Stage */}
              <div className="bg-light-surface-container-low rounded-xl px-4 py-5 sm:px-gutter-md sm:py-gutter-lg flex flex-col items-center justify-center text-center gap-3 sm:gap-gutter-md">
                {(voiceState === 'idle' || voiceState === 'paused') && (
                  <>
                    <button
                      type="button"
                      aria-label={t.pressToSpeak}
                      onClick={onPrimaryVoiceTap}
                      className="inline-flex items-center justify-center w-20 h-20 sm:w-24 sm:h-24 rounded-full bg-light-primary text-light-on-primary shadow-md ring-8 ring-light-surface-variant hover:bg-light-primary-container active:scale-95 transition-transform"
                    >
                      <Mic className="w-9 h-9 sm:w-10 sm:h-10" aria-hidden="true" />
                    </button>
                    <div className="flex flex-col items-center gap-1" aria-live="polite">
                      <p className="font-body text-title-md text-light-primary">
                        {voiceState === 'paused' ? lv.states.paused.label : t.pressToSpeak}
                      </p>
                      <p className="font-body text-body-md text-light-on-surface-variant max-w-md">
                        {t.pressHint}
                      </p>
                    </div>
                  </>
                )}

                {(voiceState === 'listening' || voiceState === 'hearing') && (
                  <div className="flex flex-col items-center gap-4 w-full" aria-live="polite">
                    <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-light-secondary-container text-light-on-secondary-container">
                      <span className="w-2.5 h-2.5 rounded-full bg-light-error animate-pulse" />
                      <span className="font-body text-label-sm">
                        {lv.states[voiceState]?.label || t.recording}
                      </span>
                      <span className="font-mono text-mono-sm font-bold tabular-nums">
                        {mm}:{ss}
                      </span>
                    </div>
                    <div className="flex items-center justify-center gap-1.5 h-12" aria-hidden="true">
                      {[0.55, 0.9, 0.7, 1.0, 0.8, 0.6, 0.5].map((mult, idx) => (
                        <span
                          key={idx}
                          className="w-1.5 rounded-full bg-light-primary transition-[height] duration-75 motion-reduce:transition-none"
                          style={{ height: `${Math.max(8, Math.round(8 + level * 36 * mult))}px` }}
                        />
                      ))}
                    </div>
                    <button
                      type="button"
                      onClick={onPrimaryVoiceTap}
                      className="inline-flex items-center justify-center gap-2 min-h-[48px] px-6 rounded-full bg-light-error text-light-on-error shadow-sm font-body text-label-lg"
                    >
                      <Square className="w-4 h-4 fill-current" />
                      <span>{t.stop}</span>
                    </button>
                  </div>
                )}

                {(voiceState === 'transcribing' || voiceState === 'thinking') && (
                  <div className="flex flex-col items-center gap-2 py-4" aria-live="polite">
                    <p className="font-body text-title-md text-light-primary animate-pulse">
                      {t.transcribing}
                    </p>
                    <p className="font-body text-body-md text-light-on-surface-variant">
                      {t.transcribingSub}
                    </p>
                  </div>
                )}

                {voiceState === 'speaking' && (
                  <div className="flex flex-col items-center gap-3 py-4" aria-live="polite">
                    <p className="font-body text-title-md text-light-primary">
                      {lv.states.speaking.label}
                    </p>
                    <button
                      type="button"
                      onClick={onPrimaryVoiceTap}
                      className="inline-flex items-center justify-center gap-2 min-h-[48px] px-6 rounded-full bg-light-error text-light-on-error shadow-sm font-body text-label-lg"
                    >
                      <Square className="w-4 h-4 fill-current" />
                      <span>{t.stop}</span>
                    </button>
                  </div>
                )}

                {voiceState === 'error' && (
                  <div className="w-full max-w-xl text-left bg-light-error-container text-light-on-error-container rounded-xl p-gutter-md flex flex-col gap-3">
                    <div className="flex items-start gap-2.5">
                      <MicOff className="w-5 h-5 shrink-0 mt-0.5" />
                      <div className="flex flex-col gap-1">
                        <span className="font-body text-title-md">{t.errTitle}</span>
                        <span className="font-body text-body-md">
                          {voiceErrorCode ? mapApiError({ code: voiceErrorCode }, lang) : t.errSub}
                        </span>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center justify-end gap-2.5">
                      <button
                        type="button"
                        onClick={onPrimaryVoiceTap}
                        className="inline-flex items-center gap-1.5 min-h-[48px] px-4 rounded-full bg-light-surface-container-lowest text-light-on-surface font-body text-label-lg"
                      >
                        <RefreshCw className="w-4 h-4" />
                        <span>{t.tryAgain}</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          onCancelVoice?.()
                          textInputRef.current?.focus()
                        }}
                        className="inline-flex items-center gap-1.5 min-h-[48px] px-4 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg"
                      >
                        <Keyboard className="w-4 h-4" />
                        <span>{t.typeInstead}</span>
                      </button>
                    </div>
                  </div>
                )}
              </div>

              {/* Photo Preview */}
              {photoUrl && (
                <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-lg bg-light-surface-container-low border border-light-primary/35">
                  <div className="flex items-center gap-3 min-w-0">
                    <img
                      src={photoUrl}
                      alt={t.photoReady}
                      className="w-14 h-14 sm:w-16 sm:h-16 rounded-md object-cover border border-light-outline-variant shrink-0"
                    />
                    <span className="font-body text-label-sm sm:text-label-lg text-light-on-surface">
                      {t.photoReady}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 ml-auto">
                    <button
                      type="button"
                      onClick={() => submitText(questionText, 'voice_action')}
                      className="inline-flex items-center gap-1.5 min-h-11 px-4 rounded-full bg-light-primary text-light-on-primary shadow-xs hover:bg-light-primary-container font-body text-label-sm font-semibold"
                    >
                      <Send className="w-3.5 h-3.5" aria-hidden="true" />
                      <span>{t.diagnoseBtn}</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      className="min-h-11 px-3.5 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-body text-label-sm"
                    >
                      {t.photoRetake}
                    </button>
                    <button
                      type="button"
                      aria-label={t.removePhoto}
                      onClick={clearPhoto}
                      className="min-w-11 min-h-11 grid place-items-center rounded-full bg-light-surface-container-lowest border border-light-outline-variant"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              )}

              {photoError && (
                <p role="alert" className="font-body text-body-md text-light-error">
                  {photoError}
                </p>
              )}

              {/* Text Input + Labeled Photo Button */}
              <footer className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5 sm:gap-3">
                <input
                  id="home-plant-photo"
                  name="plant_photo"
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={handlePhotoPick}
                />
                <div className="flex items-center gap-2 flex-1">
                  <button
                    type="button"
                    aria-label={t.photoBtn}
                    onClick={() => fileInputRef.current?.click()}
                    className="inline-flex items-center justify-center gap-2 min-h-12 px-3.5 rounded-md bg-light-surface-container-low hover:bg-light-surface-variant text-light-primary border border-light-outline-variant font-body text-label-sm shrink-0"
                  >
                    <Camera className="w-5 h-5" aria-hidden="true" />
                    <span className="hidden sm:inline">{t.photoBtn}</span>
                  </button>

                  <input
                    id="home-question-input"
                    name="question"
                    ref={textInputRef}
                    type="text"
                    aria-label={t.inputPh}
                    value={questionText}
                    onChange={e => setQuestionText(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter') submitText(questionText)
                    }}
                    placeholder={t.inputPh}
                    className="flex-1 min-w-0 min-h-12 px-4 py-3 rounded-md bg-light-surface-container-low text-light-on-surface placeholder:text-light-on-surface-variant border border-light-outline-variant font-body text-body-md"
                  />
                </div>

                <button
                  type="button"
                  disabled={!canSend}
                  onClick={() => submitText(questionText)}
                  className="inline-flex items-center justify-center gap-2 min-h-12 px-6 rounded-full bg-light-primary text-light-on-primary shadow-sm hover:bg-light-primary-container disabled:opacity-45 disabled:cursor-not-allowed font-body text-label-lg shrink-0"
                >
                  <Send className="w-4 h-4" aria-hidden="true" />
                  <span>{t.send}</span>
                </button>
              </footer>
            </article>

            {/* Sample Questions */}
            <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-lg shadow-sm border border-light-outline-variant/30 flex flex-col gap-3 sm:gap-gutter-md">
              <h2 className="font-body text-title-md sm:text-headline-md text-light-on-surface">
                {t.samplesTitle}
              </h2>
              <div className="flex flex-col gap-2.5 sm:gap-3">
                {visibleSamples.map((q, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => onAsk({ text: q, source: 'prompt' })}
                    className="w-full min-h-12 text-left flex items-center justify-between gap-3 p-3.5 sm:p-4 rounded-md bg-light-surface-container-low hover:bg-light-surface-container transition-colors"
                  >
                    <span className="font-body text-body-md text-light-on-surface">{q}</span>
                    <ArrowRight className="w-5 h-5 text-light-primary shrink-0" aria-hidden="true" />
                  </button>
                ))}
              </div>
            </article>
          </section>

          {/* Right 5 Columns */}
          <aside className="lg:col-span-5 flex flex-col gap-4 sm:gap-gutter-lg">
            {/* Today's Local Weather & Reminders */}
            <WeatherSummaryCard
              lang={lang}
              dashboard={dashboard}
              loading={dashboardLoading}
              onOpenProfile={onOpenProfile}
              onToggleReminder={onToggleReminder}
            />

            {/* Government Schemes for You */}
            <SchemesCard
              lang={lang}
              profileKey={`${user?.profile?.state || ''}|${user?.profile?.irrigation_type || ''}|${user?.profile?.crops || ''}|${user?.profile?.land_acres ?? ''}`}
              onAsk={onAsk}
              onSpeakSegments={onSpeakSegments}
              onStopAudio={onStopAudio}
              activeSpeechKey={activeSpeechKey}
              activeMessageId={activeMessageId}
              voiceState={voiceState}
            />

            {/* Farming Topics */}
            <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-lg shadow-sm border border-light-outline-variant/30 flex flex-col gap-3 sm:gap-gutter-md">
              <div>
                <h2 className="font-body text-title-md sm:text-headline-md text-light-on-surface">
                  {t.topicsTitle}
                </h2>
                <p className="font-body text-body-md text-light-on-surface-variant">{t.topicsSub}</p>
              </div>
              <div className="grid grid-cols-2 gap-3">
                {t.topics.map(({ title, sub, prompt, Icon }) => (
                  <button
                    key={title}
                    type="button"
                    onClick={() => onAsk({ text: prompt, source: 'prompt' })}
                    className="min-h-16 text-left flex items-center gap-3 p-3 sm:p-3.5 rounded-md bg-light-surface-container-low hover:bg-light-surface-variant transition-colors"
                  >
                    <span className="w-9 h-9 sm:w-10 sm:h-10 rounded-full bg-light-surface-container-lowest flex items-center justify-center text-light-primary shrink-0 shadow-xs">
                      <Icon className="w-5 h-5" aria-hidden="true" />
                    </span>
                    <div className="min-w-0">
                      <span className="block font-body text-label-lg text-light-on-surface truncate">
                        {title}
                      </span>
                      <span className="block font-body text-label-sm text-light-on-surface-variant truncate">
                        {sub}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            </article>

            {/* Recent Chats History with Protected Clear Action */}
            <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-lg shadow-sm border border-light-outline-variant/30 flex flex-col gap-3 sm:gap-gutter-md">
              <header className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <History className="w-5 h-5 text-light-primary" aria-hidden="true" />
                  <h2 className="font-body text-title-md sm:text-headline-md text-light-on-surface">
                    {t.historyTitle}
                  </h2>
                  <span className="px-2 py-0.5 rounded-full bg-light-surface-container-low font-body text-xs text-light-on-surface-variant">
                    {conversations.length}
                  </span>
                </div>

                {conversations.length > 0 && !confirmingClear && (
                  <button
                    type="button"
                    onClick={() => setConfirmingClear(true)}
                    className="inline-flex items-center gap-1.5 min-h-9 px-3 rounded-full bg-light-surface-container-low text-light-on-surface-variant hover:bg-light-error-container hover:text-light-on-error-container font-body text-xs font-semibold transition-colors"
                  >
                    <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>{t.clearChats}</span>
                  </button>
                )}

                {conversations.length > 0 && confirmingClear && (
                  <div className="inline-flex items-center gap-1.5">
                    <span className="font-body text-xs text-light-error font-semibold">
                      {t.confirmClear}
                    </span>
                    <button
                      type="button"
                      onClick={confirmClearHistory}
                      className="min-h-8 px-2.5 rounded-full bg-light-error text-light-on-error font-body text-xs font-semibold"
                    >
                      {t.yesClear}
                    </button>
                    <button
                      type="button"
                      onClick={() => setConfirmingClear(false)}
                      className="min-h-8 px-2.5 rounded-full bg-light-surface-container-low text-light-on-surface font-body text-xs font-semibold"
                    >
                      {t.cancelClear}
                    </button>
                  </div>
                )}
              </header>

              {conversations.length === 0 ? (
                <p className="font-body text-body-md text-light-on-surface-variant py-2">
                  {t.historyEmpty}
                </p>
              ) : (
                <div className="flex flex-col gap-2.5">
                  {conversations.slice(0, 5).map(c => (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => onOpenConversation(c.id)}
                      className="w-full min-h-12 text-left flex items-center justify-between gap-3 p-3.5 rounded-md bg-light-surface-container-low hover:bg-light-surface-container transition-colors"
                    >
                      <div className="flex flex-col gap-0.5 min-w-0">
                        <span className="font-body text-body-md text-light-on-surface truncate">
                          {c.title}
                        </span>
                        <span className="font-body text-label-sm text-light-on-surface-variant">
                          {formatLocalDate(c.updated_at, lang)}
                        </span>
                      </div>
                      <ChevronRight className="w-5 h-5 text-light-primary shrink-0" />
                    </button>
                  ))}
                </div>
              )}
            </article>
          </aside>
        </div>
      </main>
    </div>
  )
}
