import { useState } from 'react'
import { ArrowRight, Eye, EyeOff, Lock, Phone, UserCheck } from 'lucide-react'
import BrandHeader from './BrandHeader.jsx'
import { guestLogin, loginAccount } from '../services/api.js'

const COPY = {
  mr: {
    title: 'पुन्हा स्वागत आहे!',
    sub: 'तुमच्या शेती खात्यात प्रवेश करण्यासाठी माहिती भरा.',
    phone: 'मोबाईल क्रमांक',
    pass: 'पासवर्ड',
    showPass: 'पासवर्ड पहा',
    hidePass: 'पासवर्ड लपवा',
    btn: 'प्रवेश करा',
    signingIn: 'प्रवेश करत आहे...',
    or: 'किंवा',
    guest: 'अतिथी म्हणून सुरू ठेवा',
    noAcc: 'नवीन शेतकरी आहात?',
    signup: 'नवीन खाते तयार करा',
    badMobile: 'कृपया १० अंकी वैध मोबाईल क्रमांक टाका.',
    badCreds: 'मोबाईल क्रमांक किंवा पासवर्ड चुकीचा आहे.',
    genericErr: 'प्रवेश करताना अडचण आली. पुन्हा प्रयत्न करा.',
  },
  hi: {
    title: 'फिर से स्वागत है!',
    sub: 'अपने किसान खाते में प्रवेश करने के लिए जानकारी भरें।',
    phone: 'मोबाइल नंबर',
    pass: 'पासवर्ड',
    showPass: 'पासवर्ड देखें',
    hidePass: 'पासवर्ड छिपाएं',
    btn: 'लॉग इन करें',
    signingIn: 'लॉग इन हो रहा है...',
    or: 'या',
    guest: 'अतिथि के रूप में जारी रखें',
    noAcc: 'नए किसान हैं?',
    signup: 'नया खाता बनाएं',
    badMobile: 'कृपया 10 अंकों का सही मोबाइल नंबर दर्ज करें।',
    badCreds: 'मोबाइल नंबर या पासवर्ड गलत है।',
    genericErr: 'लॉग इन करने में समस्या आई। फिर से प्रयास करें।',
  },
  en: {
    title: 'Welcome Back!',
    sub: 'Enter your details to access your farming assistant.',
    phone: 'Mobile Number',
    pass: 'Password',
    showPass: 'Show password',
    hidePass: 'Hide password',
    btn: 'Sign In',
    signingIn: 'Signing in...',
    or: 'or',
    guest: 'Continue as Guest',
    noAcc: 'New farmer?',
    signup: 'Create New Account',
    badMobile: 'Please enter a valid 10-digit mobile number.',
    badCreds: 'Incorrect mobile number or password.',
    genericErr: 'Could not sign in. Please try again.',
  },
}

export function normalizeIndianMobile(raw) {
  const digits = raw.replace(/\D/g, '')
  const ten = digits.length === 12 && digits.startsWith('91') ? digits.slice(2) : digits
  return /^[6-9]\d{9}$/.test(ten) ? ten : ''
}

export default function SignInScreen({ lang, onLangChange, onSuccess, onGoSignUp }) {
  const t = COPY[lang] || COPY.en
  const [mobile, setMobile] = useState('')
  const [password, setPassword] = useState('')
  const [showPass, setShowPass] = useState(false)
  const [busy, setBusy] = useState(false)
  const [errorKey, setErrorKey] = useState('')

  async function handleSubmit(e) {
    e.preventDefault()
    setErrorKey('')
    const cleanMobile = normalizeIndianMobile(mobile)
    if (!cleanMobile) {
      setErrorKey('badMobile')
      return
    }
    setBusy(true)
    try {
      const user = await loginAccount({ mobile: cleanMobile, password })
      onSuccess(user)
    } catch (err) {
      setErrorKey(err.status === 401 ? 'badCreds' : 'genericErr')
    } finally {
      setBusy(false)
    }
  }

  async function handleGuest() {
    setErrorKey('')
    setBusy(true)
    try {
      const user = await guestLogin(lang)
      onSuccess(user)
    } catch {
      setErrorKey('genericErr')
    } finally {
      setBusy(false)
    }
  }

  const errorText = errorKey ? t[errorKey] || t.genericErr : ''
  const mobileInvalid = errorKey === 'badMobile' || errorKey === 'badCreds'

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
              <label htmlFor="signin-mobile" className="font-body text-label-sm text-light-on-surface">
                {t.phone}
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
                  id="signin-mobile"
                  name="mobile"
                  type="tel"
                  inputMode="numeric"
                  autoComplete="tel-national"
                  required
                  aria-invalid={mobileInvalid}
                  value={mobile}
                  onChange={e => {
                    setMobile(e.target.value)
                    if (errorKey === 'badMobile') setErrorKey('')
                  }}
                  placeholder="98230 45112"
                  className={`w-full min-h-12 pl-20 pr-4 py-3 rounded-md bg-light-surface-container-low text-light-on-surface placeholder:text-light-on-surface-variant border font-body text-body-md ${
                    mobileInvalid ? 'border-light-error' : 'border-light-outline-variant'
                  }`}
                />
              </div>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="signin-password" className="font-body text-label-sm text-light-on-surface">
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
                  id="signin-password"
                  name="password"
                  type={showPass ? 'text' : 'password'}
                  autoComplete="current-password"
                  required
                  aria-invalid={errorKey === 'badCreds'}
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className={`w-full min-h-12 pl-11 pr-12 py-3 rounded-md bg-light-surface-container-low text-light-on-surface placeholder:text-light-on-surface-variant border font-body text-body-md ${
                    errorKey === 'badCreds' ? 'border-light-error' : 'border-light-outline-variant'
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

            <button
              type="submit"
              disabled={busy}
              className="w-full min-h-12 mt-2 inline-flex items-center justify-center gap-2 px-6 py-3 rounded-full bg-light-primary text-light-on-primary shadow-sm hover:bg-light-primary-container disabled:opacity-60 active:scale-[0.99] transition-colors duration-[var(--duration-state-change)] ease-[var(--ease-state-change)] font-body text-label-lg"
            >
              <span>{busy ? t.signingIn : t.btn}</span>
              <ArrowRight className="w-5 h-5" aria-hidden="true" />
            </button>
          </form>

          <div className="flex items-center gap-3">
            <div className="flex-1 h-px bg-light-outline-variant/50" />
            <span className="font-body text-label-sm text-light-on-surface-variant">{t.or}</span>
            <div className="flex-1 h-px bg-light-outline-variant/50" />
          </div>

          <button
            type="button"
            disabled={busy}
            onClick={handleGuest}
            className="w-full min-h-12 inline-flex items-center justify-center gap-2 px-5 py-3 rounded-full bg-light-secondary-container text-light-on-secondary-container hover:bg-light-surface-container-high disabled:opacity-60 active:scale-[0.99] transition-colors duration-[var(--duration-state-change)] ease-[var(--ease-state-change)] font-body text-label-lg"
          >
            <UserCheck className="w-5 h-5" aria-hidden="true" />
            <span>{t.guest}</span>
          </button>

          <footer className="text-center pt-1">
            <p className="font-body text-body-md text-light-on-surface-variant">
              <span>{t.noAcc}</span>{' '}
              <button
                type="button"
                onClick={onGoSignUp}
                className="font-body text-label-lg text-light-primary hover:underline min-h-12 px-1"
              >
                {t.signup}
              </button>
            </p>
          </footer>
        </article>
      </main>
    </div>
  )
}
