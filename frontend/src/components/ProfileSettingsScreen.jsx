import { useEffect, useState } from 'react'
import {
  ArrowLeft,
  BadgeCheck,
  Check,
  CheckCircle2,
  LogOut,
  Plus,
  Save,
  Trash2,
  User,
  UserPlus,
  Volume2,
  X,
} from 'lucide-react'
import BrandHeader from './BrandHeader.jsx'
import { VOICE_LANGS } from './HomeScreen.jsx'
import { LIVE_VOICE_COPY } from '../locales/liveVoice.js'
import { updateProfile } from '../services/api.js'
import { INDIAN_STATES, stateLabel } from '../locales/states.js'

const CROP_OPTIONS = [
  { key: 'wheat', mr: 'गहू', hi: 'गेहूं', en: 'Wheat' },
  { key: 'rice', mr: 'भात (धान)', hi: 'धान (चावल)', en: 'Rice / Paddy' },
  { key: 'maize', mr: 'मका', hi: 'मक्का', en: 'Maize' },
  { key: 'chickpea', mr: 'हरभरा', hi: 'चना', en: 'Chickpea' },
  { key: 'mustard', mr: 'मोहरी', hi: 'सरसों', en: 'Mustard' },
  { key: 'soybean', mr: 'सोयाबीन', hi: 'सोयाबीन', en: 'Soybean' },
  { key: 'cotton', mr: 'कापूस', hi: 'कपास', en: 'Cotton' },
  { key: 'sugarcane', mr: 'ऊस', hi: 'गन्ना', en: 'Sugarcane' },
  { key: 'onion', mr: 'कांदा', hi: 'प्याज', en: 'Onion' },
  { key: 'tomato', mr: 'टोमॅटो', hi: 'टमाटर', en: 'Tomato' },
  { key: 'potato', mr: 'बटाटा', hi: 'आलू', en: 'Potato' },
  { key: 'millet', mr: 'बाजरी / ज्वारी', hi: 'बाजरा / ज्वार', en: 'Millet' },
  { key: 'groundnut', mr: 'भुईमूग', hi: 'मूंगफली', en: 'Groundnut' },
  { key: 'grapes', mr: 'द्राक्षे', hi: 'अंगूर', en: 'Grapes' },
]

const CROP_ALIAS_TO_KEY = (() => {
  const map = new Map()
  for (const c of CROP_OPTIONS) {
    for (const raw of [c.key, c.en, c.mr, c.hi]) {
      if (!raw) continue
      const low = raw.trim().toLowerCase()
      map.set(low, c.key)
      // Also index sub-parts around "/" or "()" e.g. "भात (धान)" -> "भात", "धान", "rice / paddy" -> "rice", "paddy"
      low
        .split(/[/(),]+/)
        .map(s => s.trim())
        .filter(Boolean)
        .forEach(part => map.set(part, c.key))
    }
  }
  map.set('soyabean', 'soybean')
  map.set('chana', 'chickpea')
  map.set('gram', 'chickpea')
  map.set('paddy', 'rice')
  return map
})()

function normalizeCropToken(raw) {
  const clean = String(raw || '').trim().toLowerCase()
  if (!clean) return ''
  return CROP_ALIAS_TO_KEY.get(clean) || clean
}

const IRRIGATION_OPTIONS = [
  { value: 'Drip', mr: 'ठिबक सिंचन (Drip)', hi: 'ड्रिप सिंचाई (Drip)', en: 'Drip Irrigation' },
  { value: 'Sprinkler', mr: 'तुषार सिंचन (Sprinkler)', hi: 'स्प्रिंकलर सिंचाई', en: 'Sprinkler' },
  { value: 'Well / Borewell', mr: 'विहीर / बोअरवेल', hi: 'कुआं / बोरवेल', en: 'Well / Borewell' },
  { value: 'Canal', mr: 'कालवा (Canal)', hi: 'नहर (Canal)', en: 'Canal' },
  { value: 'Rainfed', mr: 'कोरडवाहू (पावसावर)', hi: 'वर्षा आधारित (Rainfed)', en: 'Rainfed' },
]

const COPY = {
  mr: {
    back: 'मागे जा',
    title: 'शेतकरी प्रोफाइल व सेटिंग्ज',
    saved: 'बदल जतन केले आहेत',
    guestBanner: 'तुमचे संवाद आणि माहिती जतन करण्यासाठी खाते तयार करा.',
    createAcc: 'खाते तयार करा',
    guestBadge: 'अतिथी वापरकर्ता',
    verifiedBadge: 'नोंदणीकृत शेतकरी',
    farmTitle: 'शेतीची माहिती',
    farmSub: 'अचूक हवामान आणि पीक सल्ल्यासाठी माहिती अद्ययावत ठेवा.',
    village: 'गाव / शहर',
    taluka: 'तालुका',
    district: 'जिल्हा',
    state: 'राज्य',
    statePh: 'राज्य निवडा',
    landAcres: 'एकूण शेती (एकर)',
    irrigation: 'सिंचन प्रकार',
    irrigationPh: 'सिंचन प्रकार निवडा',
    cropsLabel: 'माझी मुख्य पिके',
    customCropPh: 'इतर पीक जोडा (उदा. हळद)',
    addCropBtn: 'जोडा',
    voiceTitle: 'आवाज व भाषा सेटिंग्ज',
    voiceSub: 'किसान मित्र तुमच्याशी कोणत्या भाषेत व वेगाने बोलावे ते निवडा.',
    defaultVoiceLang: 'बोलण्याची मुख्य भाषा',
    voiceGenderLabel: 'सल्लागाराचा आवाज',
    voiceGenderSub: 'तुमच्या पसंतीनुसार महिला किंवा पुरुष आवाज निवडा.',
    femaleVoice: 'महिला आवाज',
    maleVoice: 'पुरुष आवाज',
    autoRead: 'उत्तरे आपोआप वाचून दाखवा',
    autoReadSub: 'नवीन उत्तर आल्यावर लगेच आवाजात ऐकवा.',
    slowSpeech: 'स्पष्ट आणि हळू बोलण्याचा वेग',
    slowSpeechSub: 'औषध मात्रा व नावे नीट समजण्यासाठी मध्यम वेग वापरा.',
    clearHistory: 'संवाद इतिहास मिटवा',
    confirmClear: 'सर्व संवाद मिटवायचे?',
    yesClear: 'होय, मिटवा',
    cancelClear: 'रद्द',
    clearedMsg: 'संवाद इतिहास मिटवला.',
    saveBtn: 'बदल जतन करा',
    saving: 'जतन करत आहे...',
    signOut: 'बाहेर पडा',
    saveErr: 'बदल जतन करताना अडचण आली.',
  },
  hi: {
    back: 'वापस जाएं',
    title: 'किसान प्रोफाइल और सेटिंग्स',
    saved: 'बदलाव सहेजे गए हैं',
    guestBanner: 'अपनी चैट और जानकारी सहेजने के लिए खाता बनाएं।',
    createAcc: 'खाता बनाएं',
    guestBadge: 'अतिथि उपयोगकर्ता',
    verifiedBadge: 'पंजीकृत किसान',
    farmTitle: 'खेती की जानकारी',
    farmSub: 'सही मौसम और फसल सलाह के लिए अपनी जानकारी अपडेट रखें।',
    village: 'गाँव / शहर',
    taluka: 'तहसील / तालुका',
    district: 'जिला',
    state: 'राज्य',
    statePh: 'राज्य चुनें',
    landAcres: 'कुल खेती (एकड़)',
    irrigation: 'सिंचाई प्रकार',
    irrigationPh: 'सिंचाई प्रकार चुनें',
    cropsLabel: 'मेरी मुख्य फसलें',
    customCropPh: 'अन्य फसल जोड़ें (जैसे हल्दी)',
    addCropBtn: 'जोड़ें',
    voiceTitle: 'आवाज और भाषा सेटिंग्स',
    voiceSub: 'चुनें कि किसान मित्र आपसे किस भाषा और गति में बात करे।',
    defaultVoiceLang: 'बोलने की मुख्य भाषा',
    voiceGenderLabel: 'सलाहकार की आवाज़',
    voiceGenderSub: 'अपनी पसंद के अनुसार महिला या पुरुष आवाज़ चुनें।',
    femaleVoice: 'महिला आवाज़',
    maleVoice: 'पुरुष आवाज़',
    autoRead: 'जवाब अपने आप बोलकर सुनाएं',
    autoReadSub: 'नया जवाब आते ही आवाज में सुनाएं।',
    slowSpeech: 'स्पष्ट और धीमी बोलने की गति',
    slowSpeechSub: 'दवा की मात्रा और नाम साफ समझने के लिए मध्यम गति रखें।',
    clearHistory: 'चैट इतिहास मिटाएं',
    confirmClear: 'सभी चैट मिटाएं?',
    yesClear: 'हाँ, मिटाएं',
    cancelClear: 'रद्द',
    clearedMsg: 'चैट इतिहास मिटाया गया।',
    saveBtn: 'बदलाव सहेजें',
    saving: 'सहेज रहे हैं...',
    signOut: 'लॉग आउट',
    saveErr: 'बदलाव सहेजने में समस्या आई।',
  },
  en: {
    back: 'Back',
    title: 'Farmer Profile & Settings',
    saved: 'Changes saved',
    guestBanner: 'Create an account to save your chats and details.',
    createAcc: 'Create Account',
    guestBadge: 'Guest User',
    verifiedBadge: 'Registered Farmer',
    farmTitle: 'Farm Details',
    farmSub: 'Keep your location and crops updated for accurate weather and advice.',
    village: 'Village / Town',
    taluka: 'Taluka / Tehsil',
    district: 'District',
    state: 'State',
    statePh: 'Select state',
    landAcres: 'Farm Size (Acres)',
    irrigation: 'Irrigation Type',
    irrigationPh: 'Select irrigation type',
    cropsLabel: 'My Primary Crops',
    customCropPh: 'Add another crop (e.g. Turmeric)',
    addCropBtn: 'Add',
    voiceTitle: 'Voice & Language Settings',
    voiceSub: 'Choose how Kisan Mitra speaks with you.',
    defaultVoiceLang: 'Default Voice Language',
    voiceGenderLabel: 'Advisor Voice',
    voiceGenderSub: 'Choose a female or male speaking voice.',
    femaleVoice: 'Female',
    maleVoice: 'Male',
    autoRead: 'Auto-Read Answers Aloud',
    autoReadSub: 'Automatically read new answers out loud.',
    slowSpeech: 'Clear & Slow Speech',
    slowSpeechSub: 'Use a steady pace so crop names and steps are easy to follow.',
    clearHistory: 'Clear Chat History',
    confirmClear: 'Clear all chat history?',
    yesClear: 'Yes, clear',
    cancelClear: 'Cancel',
    clearedMsg: 'Chat history cleared.',
    saveBtn: 'Save Changes',
    saving: 'Saving...',
    signOut: 'Sign Out',
    saveErr: 'Could not save changes. Please try again.',
  },
}

export default function ProfileSettingsScreen({
  lang,
  onLangChange,
  voiceLang,
  onVoiceLangChange,
  continuousListening,
  onContinuousListeningChange,
  user,
  onUserUpdate,
  onProfileSaved,
  onClearConversations,
  onBack,
  onGoSignUp,
  onLogout,
}) {
  const t = COPY[lang] || COPY.en
  const lv = LIVE_VOICE_COPY[lang] || LIVE_VOICE_COPY.en
  const p = user?.profile || {}

  const [village, setVillage] = useState(p.village || '')
  const [taluka, setTaluka] = useState(p.taluka || '')
  const [district, setDistrict] = useState(p.district || '')
  const [stateName, setStateName] = useState(p.state || '')
  const [landAcres, setLandAcres] = useState(p.land_acres ?? '')
  const [irrigationType, setIrrigationType] = useState(p.irrigation_type || '')
  const [crops, setCrops] = useState(() => {
    const rawList = Array.isArray(p.crops)
      ? p.crops
      : typeof p.crops === 'string'
        ? p.crops.split(',')
        : []
    return Array.from(new Set(rawList.map(normalizeCropToken).filter(Boolean)))
  })
  const [customCrop, setCustomCrop] = useState('')
  const [autoRead, setAutoRead] = useState(p.auto_read !== false)
  const [slowSpeech, setSlowSpeech] = useState(Boolean(p.slow_speech))
  const [selectedVoiceLang, setSelectedVoiceLang] = useState(voiceLang || p.voice_language || 'en')
  const [voiceGender, setVoiceGender] = useState(p.voice_gender === 'male' ? 'male' : 'female')

  const [busy, setBusy] = useState(false)
  const [toast, setToast] = useState('')
  const [error, setError] = useState('')
  const [confirmingClear, setConfirmingClear] = useState(false)

  useEffect(() => {
    if (voiceLang) setSelectedVoiceLang(voiceLang)
  }, [voiceLang])

  useEffect(() => {
    if (!toast) return undefined
    const timer = setTimeout(() => setToast(''), 3500)
    return () => clearTimeout(timer)
  }, [toast])

  function toggleCrop(cropKey) {
    setCrops(prev =>
      prev.includes(cropKey) ? prev.filter(c => c !== cropKey) : [...prev, cropKey],
    )
  }

  function handleAddCustomCrop() {
    const clean = normalizeCropToken(customCrop)
    if (!clean) return
    if (!crops.includes(clean)) {
      setCrops(prev => [...prev, clean])
    }
    setCustomCrop('')
  }

  async function handleSave(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setToast('')
    try {
      const payload = {
        ...p,
        village: village.trim(),
        taluka: taluka.trim(),
        district: district.trim(),
        state: stateName.trim(),
        land_acres: landAcres === '' ? null : Number(landAcres),
        irrigation_type: irrigationType.trim(),
        crops: crops.join(', '),
        ui_language: lang,
        voice_language: selectedVoiceLang,
        voice_gender: voiceGender,
        auto_read: autoRead,
        slow_speech: slowSpeech,
      }
      const updated = await updateProfile(payload)
      onVoiceLangChange(selectedVoiceLang)
      onUserUpdate({ ...user, profile: updated })
      onProfileSaved?.(updated)
      setToast(t.saved)
    } catch {
      setError(t.saveErr)
    } finally {
      setBusy(false)
    }
  }

  async function handleClearHistory() {
    setConfirmingClear(false)
    await onClearConversations?.()
    setToast(t.clearedMsg)
  }

  const presetKeys = new Set(CROP_OPTIONS.map(c => c.key))
  const extraCrops = crops.filter(c => !presetKeys.has(c))

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <BrandHeader
        lang={lang}
        onLangChange={onLangChange}
        onLogoClick={onBack}
        rightSlot={
          <button
            type="button"
            onClick={onLogout}
            className="inline-flex items-center gap-2 min-h-10 sm:min-h-11 px-3.5 rounded-full bg-light-surface-container-low hover:bg-light-error-container text-light-error font-body text-label-sm"
          >
            <LogOut className="w-4 h-4" />
            <span>{t.signOut}</span>
          </button>
        }
      />

      {/* Fixed viewport toast so mobile & desktop users always see feedback right away */}
      {toast && (
        <div
          role="status"
          aria-live="polite"
          className="fixed bottom-5 left-1/2 -translate-x-1/2 z-50 inline-flex items-center gap-2 px-5 py-3 rounded-full bg-light-primary text-light-on-primary shadow-lg font-body text-label-lg"
        >
          <CheckCircle2 className="w-5 h-5 shrink-0" aria-hidden="true" />
          <span>{toast}</span>
        </div>
      )}

      <main className="flex-1 w-full max-w-6xl mx-auto px-3 sm:px-gutter-md md:px-page-margin py-3 sm:py-gutter-lg flex flex-col gap-4 sm:gap-gutter-lg">
        <div className="flex flex-col gap-1.5">
          <button
            type="button"
            onClick={onBack}
            className="inline-flex items-center gap-2 min-h-10 text-light-primary hover:text-light-primary-container w-fit font-body text-label-lg"
          >
            <ArrowLeft className="w-5 h-5" aria-hidden="true" />
            <span>{t.back}</span>
          </button>
          <h1 className="font-headline text-headline-lg-mobile md:text-display-lg text-light-on-surface">
            {t.title}
          </h1>
        </div>

        {user?.is_guest && (
          <div className="rounded-xl bg-light-secondary-container text-light-on-secondary-container p-gutter-md flex flex-wrap items-center justify-between gap-3 border border-light-outline-variant/40">
            <p className="font-body text-body-lg">{t.guestBanner}</p>
            <button
              type="button"
              onClick={onGoSignUp}
              className="inline-flex items-center gap-2 min-h-11 px-5 rounded-full bg-light-primary text-light-on-primary font-body text-label-lg"
            >
              <UserPlus className="w-5 h-5" aria-hidden="true" />
              <span>{t.createAcc}</span>
            </button>
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="rounded-xl bg-light-error-container text-light-on-error-container px-4 py-3 font-body text-body-md"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSave} className="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-gutter-lg items-start">
          {/* Left 6 Columns: Identity & Farm Details */}
          <section className="lg:col-span-6 flex flex-col gap-4 sm:gap-gutter-lg">
            <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-lg shadow-sm border border-light-outline-variant/30 flex items-center gap-gutter-md">
              <span className="w-14 h-14 sm:w-16 sm:h-16 rounded-full bg-light-primary text-light-on-primary grid place-items-center shrink-0">
                <User className="w-7 h-7 sm:w-8 sm:h-8" aria-hidden="true" />
              </span>
              <div className="flex flex-col gap-1 min-w-0">
                <h2 className="font-body text-headline-md text-light-on-surface truncate">
                  {user?.name || t.guestBadge}
                </h2>
                <p className="font-body text-body-md text-light-on-surface-variant truncate">
                  {[village, district, stateName].filter(Boolean).join(', ') || '—'}
                </p>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-light-secondary-container text-light-on-secondary-container w-fit font-body text-label-sm">
                  <BadgeCheck className="w-4 h-4" aria-hidden="true" />
                  <span>{user?.is_guest ? t.guestBadge : t.verifiedBadge}</span>
                </span>
              </div>
            </article>

            <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-lg shadow-sm border border-light-outline-variant/30 flex flex-col gap-gutter-md">
              <header>
                <h2 className="font-body text-headline-md text-light-on-surface">{t.farmTitle}</h2>
                <p className="font-body text-body-md text-light-on-surface-variant">{t.farmSub}</p>
              </header>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="flex flex-col gap-1">
                  <label htmlFor="profile-village" className="font-body text-label-sm text-light-on-surface">
                    {t.village}
                  </label>
                  <input
                    id="profile-village"
                    name="village"
                    type="text"
                    value={village}
                    onChange={e => setVillage(e.target.value)}
                    className="min-h-11 px-3.5 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-body-md"
                  />
                </div>
                <div className="flex flex-col gap-1">
                  <label htmlFor="profile-taluka" className="font-body text-label-sm text-light-on-surface">
                    {t.taluka}
                  </label>
                  <input
                    id="profile-taluka"
                    name="taluka"
                    type="text"
                    value={taluka}
                    onChange={e => setTaluka(e.target.value)}
                    className="min-h-11 px-3.5 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-body-md"
                  />
                </div>
                <div className="flex flex-col gap-1">
                  <label htmlFor="profile-district" className="font-body text-label-sm text-light-on-surface">
                    {t.district}
                  </label>
                  <input
                    id="profile-district"
                    name="district"
                    type="text"
                    value={district}
                    onChange={e => setDistrict(e.target.value)}
                    className="min-h-11 px-3.5 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-body-md"
                  />
                </div>
                <div className="flex flex-col gap-1">
                  <label htmlFor="profile-state" className="font-body text-label-sm text-light-on-surface">
                    {t.state}
                  </label>
                  <select
                    id="profile-state"
                    name="state"
                    value={stateName}
                    onChange={e => setStateName(e.target.value)}
                    className="min-h-11 pl-3.5 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-body-md"
                  >
                    <option value="">{t.statePh}</option>
                    {stateName && !INDIAN_STATES.some(s => s.value === stateName) && (
                      <option value={stateName}>{stateName}</option>
                    )}
                    {INDIAN_STATES.map(s => (
                      <option key={s.value} value={s.value}>
                        {stateLabel(s, lang)}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="flex flex-col gap-1">
                  <label htmlFor="profile-land-acres" className="font-body text-label-sm text-light-on-surface">
                    {t.landAcres}
                  </label>
                  <input
                    id="profile-land-acres"
                    name="land_acres"
                    type="number"
                    step="0.1"
                    min="0"
                    value={landAcres}
                    onChange={e => setLandAcres(e.target.value)}
                    className="min-h-11 px-3.5 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-body-md"
                  />
                </div>
                <div className="flex flex-col gap-1">
                  <label htmlFor="profile-irrigation" className="font-body text-label-sm text-light-on-surface">
                    {t.irrigation}
                  </label>
                  <select
                    id="profile-irrigation"
                    name="irrigation_type"
                    value={irrigationType}
                    onChange={e => setIrrigationType(e.target.value)}
                    className="min-h-11 pl-3.5 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-body-md"
                  >
                    <option value="">{t.irrigationPh}</option>
                    {irrigationType && !IRRIGATION_OPTIONS.some(o => o.value === irrigationType) && (
                      <option value={irrigationType}>{irrigationType}</option>
                    )}
                    {IRRIGATION_OPTIONS.map(opt => (
                      <option key={opt.value} value={opt.value}>
                        {opt[lang] || opt.en}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex flex-col gap-2.5 pt-1">
                <span className="font-body text-label-sm text-light-on-surface">{t.cropsLabel}</span>
                <div className="flex flex-wrap gap-2">
                  {CROP_OPTIONS.map(c => {
                    const label = c[lang] || c.en
                    const active = crops.includes(c.key)
                    return (
                      <button
                        key={c.key}
                        type="button"
                        aria-pressed={active}
                        onClick={() => toggleCrop(c.key)}
                        className={`inline-flex items-center gap-1.5 min-h-10 px-3.5 rounded-full font-body text-label-sm transition-colors ${
                          active
                            ? 'bg-light-primary text-light-on-primary'
                            : 'bg-light-surface-container-low text-light-on-surface border border-light-outline-variant'
                        }`}
                      >
                        {active && <Check className="w-4 h-4" />}
                        <span>{label}</span>
                      </button>
                    )
                  })}

                  {extraCrops.map(crop => (
                    <button
                      key={crop}
                      type="button"
                      aria-pressed={true}
                      onClick={() => toggleCrop(crop)}
                      className="inline-flex items-center gap-1.5 min-h-10 px-3.5 rounded-full bg-light-primary text-light-on-primary font-body text-label-sm capitalize"
                    >
                      <span>{crop}</span>
                      <X className="w-3.5 h-3.5" aria-hidden="true" />
                    </button>
                  ))}
                </div>

                <div className="flex items-center gap-2 pt-1">
                  <input
                    id="profile-custom-crop"
                    name="custom_crop"
                    type="text"
                    maxLength={40}
                    aria-label={t.customCropPh}
                    value={customCrop}
                    onChange={e => setCustomCrop(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === 'Enter') {
                        e.preventDefault()
                        handleAddCustomCrop()
                      }
                    }}
                    placeholder={t.customCropPh}
                    className="flex-1 min-w-0 min-h-10 px-3.5 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-body-md"
                  />
                  <button
                    type="button"
                    disabled={!customCrop.trim()}
                    onClick={handleAddCustomCrop}
                    className="inline-flex items-center gap-1 min-h-10 px-3.5 rounded-full bg-light-secondary-container text-light-on-secondary-container disabled:opacity-45 font-body text-label-sm"
                  >
                    <Plus className="w-4 h-4" aria-hidden="true" />
                    <span>{t.addCropBtn}</span>
                  </button>
                </div>
              </div>
            </article>
          </section>

          {/* Right 6 Columns: Voice Settings */}
          <section className="lg:col-span-6 flex flex-col gap-4 sm:gap-gutter-lg">
            <article className="bg-light-surface-container-lowest rounded-xl p-4 sm:p-gutter-lg shadow-sm border border-light-outline-variant/30 flex flex-col gap-gutter-md">
              <header className="flex items-center gap-3">
                <span className="w-10 h-10 rounded-full bg-light-surface-variant text-light-primary flex items-center justify-center shrink-0">
                  <Volume2 className="w-5 h-5" aria-hidden="true" />
                </span>
                <div>
                  <h2 className="font-body text-headline-md text-light-on-surface">{t.voiceTitle}</h2>
                  <p className="font-body text-body-md text-light-on-surface-variant">{t.voiceSub}</p>
                </div>
              </header>

              <div className="flex flex-col divide-y divide-light-outline-variant/40">
                <div className="py-4 flex flex-wrap items-center justify-between gap-3">
                  <label htmlFor="default-voice-lang" className="font-body text-title-md text-light-on-surface">
                    {t.defaultVoiceLang}
                  </label>
                  <select
                    id="default-voice-lang"
                    name="default_voice_language"
                    value={selectedVoiceLang}
                    onChange={e => setSelectedVoiceLang(e.target.value)}
                    className="min-h-11 pl-4 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-body-md"
                  >
                    {VOICE_LANGS.map(v => (
                      <option key={v.code} value={v.code}>
                        {v.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="py-4 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-col gap-0.5">
                    <span id="voice-gender-label" className="font-body text-title-md text-light-on-surface">
                      {t.voiceGenderLabel}
                    </span>
                    <span className="font-body text-body-md text-light-on-surface-variant">
                      {t.voiceGenderSub}
                    </span>
                  </div>
                  <div
                    role="radiogroup"
                    aria-labelledby="voice-gender-label"
                    className="inline-flex items-center p-1 rounded-full bg-light-surface-container-low border border-light-outline-variant/60"
                  >
                    {[
                      { key: 'female', label: t.femaleVoice },
                      { key: 'male', label: t.maleVoice },
                    ].map(opt => {
                      const active = voiceGender === opt.key
                      return (
                        <button
                          key={opt.key}
                          type="button"
                          role="radio"
                          aria-checked={active}
                          onClick={() => setVoiceGender(opt.key)}
                          className={`min-h-10 px-4 rounded-full font-body text-label-sm font-semibold transition-colors ${
                            active
                              ? 'bg-light-primary text-light-on-primary shadow-xs'
                              : 'text-light-on-surface-variant hover:text-light-on-surface'
                          }`}
                        >
                          {opt.label}
                        </button>
                      )
                    })}
                  </div>
                </div>

                <div className="py-4 flex items-center justify-between gap-gutter-md">
                  <div className="flex flex-col gap-0.5">
                    <span id="switch-autoread-label" className="font-body text-title-md text-light-on-surface">
                      {t.autoRead}
                    </span>
                    <span className="font-body text-body-md text-light-on-surface-variant">
                      {t.autoReadSub}
                    </span>
                  </div>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={autoRead}
                    aria-labelledby="switch-autoread-label"
                    onClick={() => setAutoRead(v => !v)}
                    className={`relative inline-flex h-8 w-14 shrink-0 rounded-full p-1 transition-colors ${
                      autoRead ? 'bg-light-primary' : 'bg-light-surface-container-highest'
                    }`}
                  >
                    <span
                      className={`inline-block h-6 w-6 rounded-full bg-light-on-primary shadow-sm transition-transform ${
                        autoRead ? 'translate-x-6' : 'translate-x-0'
                      }`}
                    />
                  </button>
                </div>

                <div className="py-4 flex items-center justify-between gap-gutter-md">
                  <div className="flex flex-col gap-0.5">
                    <span id="switch-slowspeech-label" className="font-body text-title-md text-light-on-surface">
                      {t.slowSpeech}
                    </span>
                    <span className="font-body text-body-md text-light-on-surface-variant">
                      {t.slowSpeechSub}
                    </span>
                  </div>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={slowSpeech}
                    aria-labelledby="switch-slowspeech-label"
                    onClick={() => setSlowSpeech(v => !v)}
                    className={`relative inline-flex h-8 w-14 shrink-0 rounded-full p-1 transition-colors ${
                      slowSpeech ? 'bg-light-primary' : 'bg-light-surface-container-highest'
                    }`}
                  >
                    <span
                      className={`inline-block h-6 w-6 rounded-full bg-light-on-primary shadow-sm transition-transform ${
                        slowSpeech ? 'translate-x-6' : 'translate-x-0'
                      }`}
                    />
                  </button>
                </div>

                <div className="py-4 flex items-center justify-between gap-gutter-md">
                  <div className="flex flex-col gap-0.5">
                    <span id="switch-continuous-label" className="font-body text-title-md text-light-on-surface">
                      {lv.continuousLabel}
                    </span>
                    <span className="font-body text-body-md text-light-on-surface-variant">
                      {lv.continuousSub}
                    </span>
                  </div>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={continuousListening}
                    aria-labelledby="switch-continuous-label"
                    onClick={() => onContinuousListeningChange?.(!continuousListening)}
                    className={`relative inline-flex h-8 w-14 shrink-0 rounded-full p-1 transition-colors ${
                      continuousListening ? 'bg-light-primary' : 'bg-light-surface-container-highest'
                    }`}
                  >
                    <span
                      className={`inline-block h-6 w-6 rounded-full bg-light-on-primary shadow-sm transition-transform ${
                        continuousListening ? 'translate-x-6' : 'translate-x-0'
                      }`}
                    />
                  </button>
                </div>
              </div>
            </article>
          </section>

          {/* Full-width bottom action bar so Save Changes applies clearly to both cards */}
          <footer className="lg:col-span-12 bg-light-surface-container-lowest rounded-xl p-4 shadow-sm border border-light-outline-variant/30 flex flex-wrap items-center justify-between gap-3">
            {!confirmingClear ? (
              <button
                type="button"
                onClick={() => setConfirmingClear(true)}
                className="inline-flex items-center gap-2 min-h-11 px-4 rounded-full text-light-error hover:bg-light-error-container font-body text-label-lg"
              >
                <Trash2 className="w-5 h-5" aria-hidden="true" />
                <span>{t.clearHistory}</span>
              </button>
            ) : (
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-body text-label-sm text-light-error">{t.confirmClear}</span>
                <button
                  type="button"
                  onClick={handleClearHistory}
                  className="min-h-10 px-4 rounded-full bg-light-error text-light-on-error font-body text-label-sm"
                >
                  {t.yesClear}
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmingClear(false)}
                  className="min-h-10 px-4 rounded-full bg-light-surface-container-low text-light-on-surface font-body text-label-sm"
                >
                  {t.cancelClear}
                </button>
              </div>
            )}

            <button
              type="submit"
              disabled={busy}
              className="inline-flex items-center justify-center gap-2 min-h-12 px-7 rounded-full bg-light-primary text-light-on-primary shadow-sm hover:bg-light-primary-container disabled:opacity-60 font-body text-label-lg ml-auto"
            >
              <Save className="w-5 h-5" aria-hidden="true" />
              <span>{busy ? t.saving : t.saveBtn}</span>
            </button>
          </footer>
        </form>
      </main>
    </div>
  )
}
