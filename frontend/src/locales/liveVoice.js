export const VOICE_LANG_NAMES = {
  mr: { mr: 'मराठीत', hi: 'मराठी में', en: 'Marathi' },
  hi: { mr: 'हिंदीत', hi: 'हिन्दी में', en: 'Hindi' },
  en: { mr: 'इंग्रजीत', hi: 'अंग्रेजी में', en: 'English' },
  kn: { mr: 'कन्नडमध्ये', hi: 'कन्नड़ में', en: 'Kannada' },
  ta: { mr: 'तामिळमध्ये', hi: 'तमिल में', en: 'Tamil' },
  te: { mr: 'तेलुगूमध्ये', hi: 'तेलुगु में', en: 'Telugu' },
  ml: { mr: 'मल्याळममध्ये', hi: 'मलयालम में', en: 'Malayalam' },
}

export const PHOTO_DEFAULT_QUESTION = {
  mr: 'या पिकावर काय रोग किंवा समस्या आहे ते सांगा.',
  hi: 'इस फसल में क्या रोग या समस्या है, कृपया बताएं।',
  en: 'What is wrong with this plant?',
  kn: 'ಈ ಬೆಳೆಗೆ ಏನು ರೋಗ ಅಥವಾ ಸಮಸ್ಯೆ ಇದೆ ಎಂದು ತಿಳಿಸಿ.',
  ta: 'இந்தப் பயிரில் என்ன நோய் அல்லது பிரச்சனை உள்ளது?',
  te: 'ఈ పంటకు ఏమి రోగం లేదా సమస్య ఉందో చెప్పండి.',
  ml: 'ഈ വിളയ്ക്ക് എന്താണ് രോഗം അല്ലെങ്കിൽ പ്രശ്നം എന്ന് പറയാമോ?',
}

const DATE_LOCALES = { mr: 'mr-IN', hi: 'hi-IN', en: 'en-IN' }

export function formatLocalDate(value, uiLang = 'mr') {
  if (!value) return ''
  try {
    const dt =
      typeof value === 'number'
        ? new Date(value < 1e12 ? value * 1000 : value)
        : new Date(value)
    if (Number.isNaN(dt.getTime())) return String(value)
    return new Intl.DateTimeFormat(DATE_LOCALES[uiLang] || 'en-IN', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    }).format(dt)
  } catch {
    return String(value)
  }
}

export const LIVE_VOICE_COPY = {
  mr: {
    modeVoice: 'आवाज',
    modeType: 'टाइप करा',
    voiceLangCaption: 'बोलण्याची भाषा',
    screenLangCaption: 'स्क्रीन भाषा',
    notRightSayAgain: 'चुकले? पुन्हा बोला',
    continuousLabel: 'सलग ऐकणे (हँड्स-फ्री)',
    continuousSub: 'उत्तर ऐकल्यानंतर आपोआप पुढचा प्रश्न ऐका.',
    hintVoice: langName => `पुढचा प्रश्न थेट ${langName} बोला — ऐकून उत्तर दिले जाईल`,
    hintPtt: langName => `बोलण्यासाठी बटण दाबा (${langName}) आणि थांबवण्यासाठी पुन्हा दाबा`,
    answerCard: {
      listen: 'ऐका',
      playing: 'वाचत आहे...',
      pause: 'थांबवा',
      resume: 'पुढे ऐका',
      stop: 'बंद करा',
      shareWhatsapp: 'WhatsApp वर पाठवा',
      tellMeMore: 'अधिक माहिती द्या',
      sourcesCount: n => `स्रोत (${n})`,
      official: 'अधिकृत',
      contactKvk: 'जवळच्या कृषी कार्यालयाशी / KVK शी संपर्क साधा',
      kvkPanelTitle: 'कृषी विज्ञान केंद्र (KVK) मदत',
      kvkPanelDesc: district =>
        `${district || 'तुमच्या'} जिल्ह्यातील जवळच्या कृषी विज्ञान केंद्राशी प्रत्यक्ष तपासणीसाठी संपर्क साधा.`,
      kvkSearchBtn: 'जवळचे KVK शोधा',
      answerByVoiceOrType: 'आवाजाने किंवा टाइप करून उत्तर द्या',
      toolNoticePrefix: 'सध्या उपलब्ध नसलेली माहिती:',
      toolDataNames: {
        local_live_feed: 'कृषी माहिती भांडार',
        get_weather: 'हवामान',
        get_mandi_prices: 'बाजारभाव',
        get_scheme_info: 'सरकारी योजना',
        web_search: 'वेब शोध',
        read_page: 'संदर्भ पान',
        reminder: 'आठवण',
        analyze_photo: 'फोटो तपासणी',
      },
      debugMismatch: 'मजकूर जुळत नाही',
    },
    states: {
      idle: { label: 'बोलण्यासाठी दाबा', btn: 'सुरू करा', aria: 'थेट आवाज सुरू करा' },
      listening: { label: 'थेट आवाज • ऐकत आहे', btn: 'थांबवा', aria: 'ऐकणे थांबवा' },
      hearing: { label: 'तुमचा आवाज ऐकू येत आहे...', btn: 'थांबवा', aria: 'बोलणे थांबवा' },
      transcribing: { label: 'आवाज शब्दांत रूपांतरित करत आहे...', btn: 'थांबवा', aria: 'प्रतीक्षा करा' },
      thinking: { label: 'उत्तर शोधत आहे...', btn: 'थांबवा', aria: 'थांबवा' },
      speaking: { label: 'उत्तर वाचून दाखवत आहे', btn: 'थांबवा', aria: 'बोलणे थांबवून ऐका' },
      paused: { label: 'थांबवले आहे • पुढे जाण्यासाठी दाबा', btn: 'पुन्हा सुरू', aria: 'ऐकणे पुन्हा सुरू करा' },
      error: { label: 'आवाजात अडचण आली', btn: 'पुन्हा प्रयत्न', aria: 'पुन्हा प्रयत्न करा' },
    },
    tools: {
      local_live_feed: 'स्थानिक कृषी माहिती तपासत आहे...',
      web_search: 'माहिती शोधत आहे...',
      read_page: 'संदर्भ वाचत आहे...',
      get_weather: 'हवामान तपासत आहे...',
      get_mandi_prices: 'बाजारभाव तपासत आहे...',
      get_scheme_info: 'योजनेची माहिती पाहत आहे...',
      reminder: 'आठवण जतन करत आहे...',
      analyze_photo: 'फोटो तपासत आहे...',
      writing: 'उत्तर तयार करत आहे...',
    },
    errors: {
      mic_denied: 'मायक्रोफोन परवानगी नाकारली आहे. ब्राउझरमध्ये परवानगी द्या किंवा टाइप मोड वापरा.',
      no_mic: 'मायक्रोफोन सापडला नाही. कृपया टाइप मोड वापरा.',
      stt_failed: 'आवाज स्पष्ट ओळखता आला नाही. पुन्हा बोला.',
      stt_paused: 'आवाज ओळखता आला नाही. पुढे जाण्यासाठी दाबा किंवा टाइप मोड वापरा.',
      idle_timeout: 'कोणताही आवाज आला नाही. पुढे जाण्यासाठी दाबा.',
      rate_limit: 'थोडा वेळ थांबा आणि पुन्हा प्रयत्न करा.',
      ask_failed: 'उत्तर मिळवताना अडचण आली. कृपया पुन्हा प्रयत्न करा.',
    },
    health: {
      netOnline: 'इंटरनेट: ऑनलाइन',
      netOffline: 'इंटरनेट: ऑफलाइन',
      voiceReady: 'आवाज: तयार',
      voiceSlow: 'आवाज: धीमा',
      voiceOffline: 'आवाज: ऑफलाइन',
    },
    sourcesCard: {
      title: 'स्रोत व माहिती मर्यादा',
      sub: 'विश्वसनीय व पारदर्शक कृषी सल्ला',
      sourcesLabel: 'संदर्भ स्रोत',
      noSources: 'अचूक माहितीसाठी प्रश्न विचारा किंवा खालील इतिहास पहा.',
    },
  },
  hi: {
    modeVoice: 'आवाज',
    modeType: 'लिखें',
    voiceLangCaption: 'बोलने की भाषा',
    screenLangCaption: 'स्क्रीन भाषा',
    notRightSayAgain: 'गलत? फिर से बोलें',
    continuousLabel: 'लगातार सुनना (हैंड्स-फ्री)',
    continuousSub: 'जवाब सुनने के बाद अपने आप अगला सवाल सुनें।',
    hintVoice: langName => `अगला सवाल सीधे ${langName} बोलें — जवाब सुनकर मिलेगा`,
    hintPtt: langName => `बोलने के लिए बटन दबाएं (${langName}) और रोकने के लिए फिर दबाएं`,
    answerCard: {
      listen: 'सुनें',
      playing: 'सुना रहे हैं...',
      pause: 'रोकें',
      resume: 'आगे सुनें',
      stop: 'बंद करें',
      shareWhatsapp: 'WhatsApp पर भेजें',
      tellMeMore: 'विस्तार से बताएं',
      sourcesCount: n => `स्रोत (${n})`,
      official: 'आधिकारिक',
      contactKvk: 'नजदीकी कृषि कार्यालय / KVK से संपर्क करें',
      kvkPanelTitle: 'कृषि विज्ञान केंद्र (KVK) सहायता',
      kvkPanelDesc: district =>
        `${district || 'आपके'} जिले के नजदीकी कृषि विज्ञान केंद्र से प्रत्यक्ष जांच के लिए संपर्क करें।`,
      kvkSearchBtn: 'नजदीकी KVK खोजें',
      answerByVoiceOrType: 'आवाज से या लिखकर जवाब दें',
      toolNoticePrefix: 'यह जानकारी अभी उपलब्ध नहीं हो सकी:',
      toolDataNames: {
        local_live_feed: 'कृषि ज्ञान भंडार',
        get_weather: 'मौसम',
        get_mandi_prices: 'मंडी भाव',
        get_scheme_info: 'सरकारी योजना',
        web_search: 'वेब खोज',
        read_page: 'स्रोत पृष्ठ',
        reminder: 'रिमाइंडर',
        analyze_photo: 'फोटो जांच',
      },
      debugMismatch: 'पाठ मेल नहीं खाता',
    },
    states: {
      idle: { label: 'बोलने के लिए दबाएं', btn: 'शुरू करें', aria: 'लाइव आवाज शुरू करें' },
      listening: { label: 'लाइव आवाज • सुन रहा है', btn: 'रोकें', aria: 'सुनना रोकें' },
      hearing: { label: 'आपकी आवाज सुन रहे हैं...', btn: 'रोकें', aria: 'बोलना रोकें' },
      transcribing: { label: 'आवाज को शब्दों में बदल रहे हैं...', btn: 'रोकें', aria: 'प्रतीक्षा करें' },
      thinking: { label: 'जवाब खोज रहे हैं...', btn: 'रोकें', aria: 'रोकें' },
      speaking: { label: 'जवाब पढ़कर सुना रहे हैं', btn: 'रोकें', aria: 'बोलना रोककर सुनें' },
      paused: { label: 'रुका हुआ • आगे बढ़ने के लिए दबाएं', btn: 'फिर शुरू', aria: 'सुनना फिर शुरू करें' },
      error: { label: 'आवाज में समस्या आई', btn: 'फिर कोशिश', aria: 'फिर कोशिश करें' },
    },
    tools: {
      local_live_feed: 'स्थानीय कृषि जानकारी देख रहे हैं...',
      web_search: 'जानकारी खोज रहे हैं...',
      read_page: 'स्रोत पढ़ रहे हैं...',
      get_weather: 'मौसम देख रहे हैं...',
      get_mandi_prices: 'मंडी भाव देख रहे हैं...',
      get_scheme_info: 'योजना की जानकारी देख रहे हैं...',
      reminder: 'रिमाइंडर सहेज रहे हैं...',
      analyze_photo: 'फोटो जांच रहे हैं...',
      writing: 'जवाब तैयार कर रहे हैं...',
    },
    errors: {
      mic_denied: 'माइक्रोफोन की अनुमति नहीं मिली। ब्राउज़र में अनुमति दें या टाइप मोड इस्तेमाल करें।',
      no_mic: 'माइक्रोफोन नहीं मिला। कृपया टाइप मोड इस्तेमाल करें।',
      stt_failed: 'आवाज स्पष्ट नहीं सुनी गई। फिर से बोलें।',
      stt_paused: 'आवाज समझ नहीं आई। जारी रखने के लिए दबाएं या टाइप मोड इस्तेमाल करें।',
      idle_timeout: 'कोई आवाज नहीं मिली। जारी रखने के लिए दबाएं।',
      rate_limit: 'कृपया थोड़ा रुककर फिर प्रयास करें।',
      ask_failed: 'जवाब लाने में समस्या आई। कृपया फिर प्रयास करें।',
    },
    health: {
      netOnline: 'इंटरनेट: ऑनलाइन',
      netOffline: 'इंटरनेट: ऑफलाइन',
      voiceReady: 'आवाज: तैयार',
      voiceSlow: 'आवाज: धीमा',
      voiceOffline: 'आवाज: ऑफलाइन',
    },
    sourcesCard: {
      title: 'स्रोत और जानकारी सीमा',
      sub: 'विश्वसनीय और पारदर्शक कृषि सलाह',
      sourcesLabel: 'संदर्भ स्रोत',
      noSources: 'स्रोत देखने के लिए सवाल पूछें या पिछली बातचीत खोलें।',
    },
  },
  en: {
    modeVoice: 'Voice',
    modeType: 'Type',
    voiceLangCaption: 'Voice language',
    screenLangCaption: 'Screen language',
    notRightSayAgain: 'Not right? Say again',
    continuousLabel: 'Continuous listening',
    continuousSub: 'Automatically listen for your next question after each answer.',
    hintVoice: langName => `Ask your next question directly in ${langName} — the answer will be read aloud`,
    hintPtt: langName => `Tap to speak in ${langName} and tap again to send`,
    answerCard: {
      listen: 'Listen',
      playing: 'Playing...',
      pause: 'Pause',
      resume: 'Resume',
      stop: 'Stop',
      shareWhatsapp: 'Share on WhatsApp',
      tellMeMore: 'Tell me more',
      sourcesCount: n => `Sources (${n})`,
      official: 'Official',
      contactKvk: 'Contact nearest agriculture office / KVK',
      kvkPanelTitle: 'Krishi Vigyan Kendra (KVK) Help',
      kvkPanelDesc: district =>
        `Reach out to your nearest KVK in ${district || 'your'} district for in-person crop inspection.`,
      kvkSearchBtn: 'Find nearest KVK',
      answerByVoiceOrType: 'Answer by voice or type',
      toolNoticePrefix: 'Live data unavailable for:',
      toolDataNames: {
        local_live_feed: 'cached farm feed',
        get_weather: 'weather',
        get_mandi_prices: 'market price',
        get_scheme_info: 'scheme details',
        web_search: 'web search',
        read_page: 'source page',
        reminder: 'reminder',
        analyze_photo: 'photo analysis',
      },
      debugMismatch: 'Speech mismatch',
    },
    states: {
      idle: { label: 'Tap to start', btn: 'Start', aria: 'Start live voice' },
      listening: { label: 'Live Voice • Listening', btn: 'Pause', aria: 'Pause listening' },
      hearing: { label: 'Listening to you...', btn: 'Pause', aria: 'Stop speaking' },
      transcribing: { label: 'Transcribing your voice...', btn: 'Pause', aria: 'Please wait' },
      thinking: { label: 'Finding your answer...', btn: 'Stop', aria: 'Stop' },
      speaking: { label: 'Speaking answer', btn: 'Stop', aria: 'Stop speaking and listen' },
      paused: { label: 'Paused • Tap to continue', btn: 'Resume', aria: 'Resume listening' },
      error: { label: 'Voice error', btn: 'Try again', aria: 'Try again' },
    },
    tools: {
      local_live_feed: 'Checking cached farm guides...',
      web_search: 'Searching farming guides...',
      read_page: 'Reading source page...',
      get_weather: 'Checking local weather...',
      get_mandi_prices: 'Checking mandi prices...',
      get_scheme_info: 'Checking scheme details...',
      reminder: 'Saving reminder...',
      analyze_photo: 'Analyzing plant photo...',
      writing: 'Preparing your answer...',
    },
    errors: {
      mic_denied: 'Microphone permission was denied. Allow mic access in your browser or switch to Type mode.',
      no_mic: 'No microphone found. Please switch to Type mode.',
      stt_failed: 'Could not hear clearly. Please speak again.',
      stt_paused: 'Could not transcribe voice. Tap to continue or switch to Type mode.',
      idle_timeout: 'No speech detected. Tap to continue.',
      rate_limit: 'Too many requests. Please wait a moment and try again.',
      ask_failed: 'Could not get an answer. Please try again.',
    },
    health: {
      netOnline: 'Internet: Online',
      netOffline: 'Internet: Offline',
      voiceReady: 'Voice: Ready',
      voiceSlow: 'Voice: Slow',
      voiceOffline: 'Voice: Offline',
    },
    sourcesCard: {
      title: 'Sources & Limits',
      sub: 'Transparent, grounded farming advice',
      sourcesLabel: 'Sources',
      noSources: 'Ask a question to view grounded sources for the latest answer.',
    },
  },
}

export function mapApiError(err, lang = 'mr') {
  const t = LIVE_VOICE_COPY[lang] || LIVE_VOICE_COPY.mr
  if (!err) return t.errors.ask_failed
  const code = typeof err === 'string' ? err : err.code
  if (err.status === 429 || code === 'rate_limited') return t.errors.rate_limit
  if (code === 'mic_denied' || code === 'denied') return t.errors.mic_denied
  if (code === 'no_mic' || code === 'noMic') return t.errors.no_mic
  if (code === 'stt_failed') return t.errors.stt_failed
  if (code === 'stt_paused') return t.errors.stt_paused
  if (code === 'idle_timeout') return t.errors.idle_timeout
  return t.errors.ask_failed
}
