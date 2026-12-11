import { useState } from 'react'
import { ArrowRight, Eye, EyeOff, Lock, MapPin, Phone, User } from 'lucide-react'
import BrandHeader from './BrandHeader.jsx'
import { normalizeIndianMobile } from './SignInScreen.jsx'
import { registerAccount } from '../services/api.js'
import { INDIAN_STATES, stateLabel } from '../locales/states.js'

const COPY = {
  mr: {
    title: 'नवीन खाते तयार करा',
    sub: 'आवाजाने शेती सल्ला, हवामान व बाजारभाव मिळवण्यासाठी नोंदणी करा.',
    name: 'पूर्ण नाव',
    namePh: 'रमेश पाटील',
    mobile: 'मोबाईल क्रमांक',
    pass: 'पासवर्ड तयार करा',
    passPh: 'किमान ६ अक्षरे',
    location: 'तुमचे ठिकाण',
    optional: '(ऐच्छिक)',
    locationHint: 'तुमच्या भागातील हवामान आणि सल्ला दाखवण्यासाठी.',
    villageLabel: 'गाव / शहर',
    villagePh: 'उदा. शिरूर',
    districtLabel: 'जिल्हा',
    districtPh: 'उदा. पुणे',
    stateLabel: 'राज्य',
    statePh: 'राज्य निवडा',
    showPass: 'पासवर्ड पहा',
    hidePass: 'पासवर्ड लपवा',
    btn: 'खाते तयार करा',
    creating: 'खाते तयार करत आहे...',
    hasAcc: 'आधीच खाते आहे?',
    signin: 'प्रवेश करा',
    badName: 'कृपया तुमचे नाव टाका (किमान २ अक्षरे).',
    badMobile: 'कृपया १० अंकी वैध मोबाईल क्रमांक टाका.',
    badPass: 'पासवर्ड किमान ६ अक्षरांचा असावा.',
    mobileTaken: 'हा मोबाईल क्रमांक आधीच नोंदवलेला आहे.',
    genericErr: 'नोंदणी करताना अडचण आली. पुन्हा प्रयत्न करा.',
  },
  hi: {
    title: 'नया खाता बनाएं',
    sub: 'आवाज से खेती सलाह, मौसम और मंडी भाव पाने के लिए पंजीकरण करें।',
    name: 'पूरा नाम',
    namePh: 'रमेश कुमार',
    mobile: 'मोबाइल नंबर',
    pass: 'पासवर्ड बनाएं',
    passPh: 'कम से कम 6 अक्षर',
    location: 'आपका स्थान',
    optional: '(वैकल्पिक)',
    locationHint: 'आपके इलाके का मौसम और सलाह दिखाने के लिए।',
    villageLabel: 'गाँव / शहर',
    villagePh: 'जैसे खन्ना',
    districtLabel: 'जिला',
    districtPh: 'जैसे लुधियाना',
    stateLabel: 'राज्य',
    statePh: 'राज्य चुनें',
    showPass: 'पासवर्ड देखें',
    hidePass: 'पासवर्ड छिपाएं',
    btn: 'खाता बनाएं',
    creating: 'खाता बन रहा है...',
    hasAcc: 'पहले से खाता है?',
    signin: 'लॉग इन करें',
    badName: 'कृपया अपना नाम दर्ज करें (कम से कम 2 अक्षर)।',
    badMobile: 'कृपया 10 अंकों का सही मोबाइल नंबर दर्ज करें।',
    badPass: 'पासवर्ड कम से कम 6 अक्षरों का होना चाहिए।',
    mobileTaken: 'यह मोबाइल नंबर पहले से पंजीकृत है।',
    genericErr: 'पंजीकरण में समस्या आई। फिर से प्रयास करें।',
  },
  en: {
    title: 'Create Account',
    sub: 'Register to get voice-first farming advice, weather, and market prices.',
    name: 'Full Name',
    namePh: 'Ramesh Kumar',
    mobile: 'Mobile Number',
    pass: 'Create Password',
    passPh: 'At least 6 characters',
    location: 'Your Location',
    optional: '(optional)',
    locationHint: 'Used to show local weather and region-specific crop advice.',
    villageLabel: 'Village / Town',
    villagePh: 'e.g. Khanna',
    districtLabel: 'District',
    districtPh: 'e.g. Ludhiana',
    stateLabel: 'State',
    statePh: 'Select state',
    showPass: 'Show password',
    hidePass: 'Hide password',
    btn: 'Create Account',
    creating: 'Creating account...',
    hasAcc: 'Already have an account?',
    signin: 'Sign In',
    badName: 'Please enter your name (at least 2 characters).',
    badMobile: 'Please enter a valid 10-digit mobile number.',
    badPass: 'Password must be at least 6 characters.',
    mobileTaken: 'This mobile number is already registered.',
    genericErr: 'Could not create account. Please try again.',
  },
}

export default function SignUpScreen({ lang, voiceLang, onLangChange, onSuccess, onGoSignIn }) {
  const t = COPY[lang] || COPY.en
  const [name, setName] = useState('')
  const [mobile, setMobile] = useState('')
  const [password, setPassword] = useState('')
  const [village, setVillage] = useState('')
  const [district, setDistrict] = useState('')
  const [stateName, setStateName] = useState('')
  const [showPass, setShowPass] = useState(false)
  const [busy, setBusy] = useState(false)
  const [errorKey, setErrorKey] = useState('')

  async function handleSubmit(e) {
    e.preventDefault()
    setErrorKey('')
    const trimmedName = name.trim()
    if (trimmedName.length < 2) {
      setErrorKey('badName')
      return
    }
    const cleanMobile = normalizeIndianMobile(mobile)
    if (!cleanMobile) {
      setErrorKey('badMobile')
      return
    }
    if (password.length < 6) {
      setErrorKey('badPass')
      return
    }
    setBusy(true)
    try {
      const user = await registerAccount({
        name: trimmedName,
        mobile: cleanMobile,
        password,
        village: village.trim(),
        district: district.trim(),
        state: stateName,
        ui_language: lang,
        voice_language: voiceLang || lang,
      })
      onSuccess(user)
    } catch (err) {
      setErrorKey(err.status === 409 ? 'mobileTaken' : 'genericErr')
    } finally {
      setBusy(false)
    }
  }

  const errorText = errorKey ? t[errorKey] || t.genericErr : ''
  const nameInvalid = errorKey === 'badName'
  const mobileInvalid = errorKey === 'badMobile' || errorKey === 'mobileTaken'
  const passInvalid = errorKey === 'badPass'

  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <BrandHeader lang={lang} onLangChange={onLangChange} />

      <main className="flex-1 w-full px-4 sm:px-gutter-md py-gutter-md sm:py-gutter-lg flex items-center justify-center">
        <article className="w-full max-w-md bg-light-surface-container-lowest rounded-xl p-5 sm:p-gutter-lg md:p-gutter-xl shadow-sm border border-light-outline-variant/30 flex flex-col gap-gutter-md sm:gap-gutter-lg">
          <header className="flex flex-col gap-1.5 text-center">
            <h1 className="font-headline text-headline-lg-mobile md:text-headline-lg text-light-on-surface text-balance">
              {t.title}
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
              {t.sub}
            </p>
          </header>

          {errorText && (
            <div
              role="alert"
              className="rounded-md bg-light-error-container text-light-on-error-container px-4 py-3 font-body text-body-md"
            >
              {errorText}
            </div>
          )}

          <form onSubmit={handleSubmit} className="flex flex-col gap-gutter-md">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="signup-name" className="font-body text-label-sm text-light-on-surface">
                {t.name}
              </label>
              <div className="relative flex items-center">
                <span
                  aria-hidden="true"
                  className="absolute left-3.5 text-light-on-surface-variant pointer-events-none flex items-center"
                >
                  <User className="w-4 h-4" />
                </span>
                <input
                  id="signup-name"
                  name="name"
                  type="text"
                  autoComplete="name"
                  required
                  aria-invalid={nameInvalid}
                  value={name}
                  onChange={e => {
                    setName(e.target.value)
                    if (nameInvalid) setErrorKey('')
                  }}
                  placeholder={t.namePh}
                  className={`w-full min-h-12 pl-11 pr-4 py-3 rounded-md bg-light-surface-container-low text-light-on-surface placeholder:text-light-on-surface-variant border font-body text-body-md ${
                    nameInvalid ? 'border-light-error' : 'border-light-outline-variant'
                  }`}
                />
              </div>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="signup-mobile" className="font-body text-label-sm text-light-on-surface">
                {t.mobile}
              </label>
              <div className="relative flex items-center">
                <span
                  aria-hidden="true"
                  className="absolute left-3.5 text-light-on-surface-variant pointer-events-none flex items-center gap-1 font-mono text-body-md"
                >
                  <Phone className="w-4 h-4" />
                  <span>+91</span>
                </span>
                <input
                  id="signup-mobile"
                  name="mobile"
                  type="tel"
                  inputMode="numeric"
                  autoComplete="tel-national"
                  required
                  aria-invalid={mobileInvalid}
                  value={mobile}
                  onChange={e => {
                    setMobile(e.target.value)
                    if (mobileInvalid) setErrorKey('')
                  }}
                  placeholder="98230 45112"
                  className={`w-full min-h-12 pl-20 pr-4 py-3 rounded-md bg-light-surface-container-low text-light-on-surface placeholder:text-light-on-surface-variant border font-body text-body-md ${
                    mobileInvalid ? 'border-light-error' : 'border-light-outline-variant'
                  }`}
                />
              </div>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="signup-password" className="font-body text-label-sm text-light-on-surface">
                {t.pass}
              </label>
              <div className="relative flex items-center">
                <span
                  aria-hidden="true"
                  className="absolute left-3.5 text-light-on-surface-variant pointer-events-none flex items-center"
                >
                  <Lock className="w-4 h-4" />
                </span>
                <input
                  id="signup-password"
                  name="password"
                  type={showPass ? 'text' : 'password'}
                  autoComplete="new-password"
                  required
                  minLength={6}
                  aria-invalid={passInvalid}
                  value={password}
                  onChange={e => {
                    setPassword(e.target.value)
                    if (passInvalid) setErrorKey('')
                  }}
                  placeholder={t.passPh}
                  className={`w-full min-h-12 pl-11 pr-12 py-3 rounded-md bg-light-surface-container-low text-light-on-surface placeholder:text-light-on-surface-variant border font-body text-body-md ${
                    passInvalid ? 'border-light-error' : 'border-light-outline-variant'
                  }`}
                />
                <button
                  type="button"
                  aria-label={showPass ? t.hidePass : t.showPass}
                  onClick={() => setShowPass(v => !v)}
                  className="absolute right-1 min-w-12 min-h-12 flex items-center justify-center text-light-on-surface-variant hover:text-light-on-surface rounded-md"
                >
                  {showPass ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                </button>
              </div>
            </div>

            <fieldset className="flex flex-col gap-2.5 pt-1 border-t border-light-outline-variant/30">
              <legend className="font-body text-label-sm text-light-on-surface inline-flex items-center gap-1.5 pr-2">
                <MapPin className="w-4 h-4 text-light-primary" aria-hidden="true" />
                <span>{t.location}</span>
                <span className="text-light-on-surface-variant font-normal">{t.optional}</span>
              </legend>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <div className="flex flex-col gap-1">
                  <label htmlFor="signup-village" className="font-body text-xs font-semibold text-light-on-surface-variant">
                    {t.villageLabel}
                  </label>
                  <input
                    id="signup-village"
                    name="village"
                    type="text"
                    autoComplete="address-level3"
                    maxLength={100}
                    value={village}
                    onChange={e => setVillage(e.target.value)}
                    placeholder={t.villagePh}
                    className="w-full min-h-11 px-3.5 py-2.5 rounded-md bg-light-surface-container-low text-light-on-surface placeholder:text-light-on-surface-variant border border-light-outline-variant font-body text-body-md"
                  />
                </div>
                <div className="flex flex-col gap-1">
                  <label htmlFor="signup-district" className="font-body text-xs font-semibold text-light-on-surface-variant">
                    {t.districtLabel}
                  </label>
                  <input
                    id="signup-district"
                    name="district"
                    type="text"
                    autoComplete="address-level2"
                    maxLength={100}
                    value={district}
                    onChange={e => setDistrict(e.target.value)}
                    placeholder={t.districtPh}
                    className="w-full min-h-11 px-3.5 py-2.5 rounded-md bg-light-surface-container-low text-light-on-surface placeholder:text-light-on-surface-variant border border-light-outline-variant font-body text-body-md"
                  />
                </div>
              </div>

              <div className="flex flex-col gap-1">
                <label htmlFor="signup-state" className="font-body text-xs font-semibold text-light-on-surface-variant">
                  {t.stateLabel}
                </label>
                <select
                  id="signup-state"
                  name="state"
                  autoComplete="address-level1"
                  value={stateName}
                  onChange={e => setStateName(e.target.value)}
                  className={`w-full min-h-11 pl-3.5 py-2.5 rounded-md bg-light-surface-container-low border border-light-outline-variant font-body text-body-md ${
                    stateName ? 'text-light-on-surface' : 'text-light-on-surface-variant'
                  }`}
                >
                  <option value="">{t.statePh}</option>
                  {INDIAN_STATES.map(s => (
                    <option key={s.value} value={s.value}>
                      {stateLabel(s, lang)}
                    </option>
                  ))}
                </select>
              </div>

              <p className="font-body text-xs text-light-on-surface-variant">{t.locationHint}</p>
            </fieldset>

            <button
              type="submit"
              disabled={busy}
              className="w-full min-h-12 mt-1 inline-flex items-center justify-center gap-2 px-6 py-3 rounded-full bg-light-primary text-light-on-primary shadow-sm hover:bg-light-primary-container disabled:opacity-60 active:scale-[0.99] transition-colors duration-[var(--duration-state-change)] ease-[var(--ease-state-change)] font-body text-label-lg"
            >
              <span>{busy ? t.creating : t.btn}</span>
              <ArrowRight className="w-5 h-5" aria-hidden="true" />
            </button>
          </form>

          <footer className="text-center pt-1">
            <p className="font-body text-body-md text-light-on-surface-variant">
              <span>{t.hasAcc}</span>{' '}
              <button
                type="button"
                onClick={onGoSignIn}
                className="font-body text-label-lg text-light-primary hover:underline min-h-11 px-1"
              >
                {t.signin}
              </button>
            </p>
          </footer>
        </article>
      </main>
    </div>
  )
}
