import { useState } from 'react'
import { UserRound, X } from 'lucide-react'
import { languages } from '../locales/content.js'
import { saveProfile, signIn, signOut } from '../services/api.js'

export default function AccountPanel({ user, labels, disabled, onAccount, onProfile }) {
  const [open, setOpen] = useState(false)
  const [registering, setRegistering] = useState(false)
  const [working, setWorking] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)

  async function run(action) {
    setWorking(true)
    setError('')
    setSaved(false)
    try {
      await action()
    } catch (failure) {
      setError(labels[failure.code] ?? labels.failure)
    } finally {
      setWorking(false)
    }
  }

  function submit(event) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    if (user) {
      const profile = Object.fromEntries(data)
      profile.auto_read = data.has('auto_read')
      run(async () => {
        onProfile(await saveProfile(profile))
        setSaved(true)
      })
    } else {
      run(async () => {
        const next = await signIn(Object.fromEntries(data), registering)
        setOpen(false)
        onAccount(next)
      })
    }
  }

  return (
    <div className="account-area">
      <button type="button" className="audio-button account-button" disabled={disabled || working}
        onClick={() => { setOpen(value => !value); setError(''); setSaved(false) }}
        aria-expanded={open} aria-controls="account-panel">
        <UserRound size={18} aria-hidden="true" /> {user ? `${labels.account} · ${user.name}` : `${labels.guest} · ${labels.signIn}`}
      </button>
      {open && (
        <section className="panel account-panel" id="account-panel" aria-labelledby="account-title">
          <header className="assistant-header">
            <h2 id="account-title">{user ? labels.account : registering ? labels.signUp : labels.signIn}</h2>
            <button className="audio-button" type="button" disabled={working} onClick={() => setOpen(false)}>
              <X size={17} aria-hidden="true" /> {labels.close}
            </button>
          </header>
          <form className="account-form" onSubmit={submit} key={user ? `${user.name}-${user.profile.voice_language}` : registering}>
            {!user && <p className="muted">{labels.guestHelp}</p>}
            <fieldset disabled={working || disabled}>
              {user ? (
                <>
                  <label>{labels.location}<input name="location" maxLength={100} defaultValue={user.profile.location} /></label>
                  <label>{labels.crops}<input name="crops" maxLength={160} defaultValue={user.profile.crops} /></label>
                  <label>{labels.voiceLanguage}<select name="voice_language" defaultValue={user.profile.voice_language}>
                    {languages.map(item => <option key={item.code} value={item.code}>{item.name}</option>)}
                  </select></label>
                  <label className="account-check"><input name="auto_read" type="checkbox" defaultChecked={user.profile.auto_read} /> {labels.autoRead}</label>
                </>
              ) : (
                <>
                  {registering && <label>{labels.name}<input name="name" autoComplete="name" maxLength={100} required /></label>}
                  <label>{labels.mobile}<input name="mobile" type="tel" autoComplete="username" maxLength={20} inputMode="tel" required /></label>
                  <label>{labels.password}<input name="password" type="password" autoComplete={registering ? 'new-password' : 'current-password'} minLength={8} maxLength={128} required /></label>
                </>
              )}
              <div className="flex flex-wrap gap-2">
                <button className="send-button" type="submit">{working ? labels.busy : user ? labels.save : registering ? labels.signUp : labels.signIn}</button>
                {user ? <button className="audio-button" type="button" onClick={() => run(async () => {
                  await signOut()
                  setOpen(false)
                  onAccount(null)
                })}>{labels.signOut}</button> : (
                  <>
                    <button className="audio-button" type="button" onClick={() => { setRegistering(!registering); setError('') }}>
                      {registering ? labels.signIn : labels.signUp}
                    </button>
                    <button className="audio-button" type="button" onClick={() => setOpen(false)}>{labels.continueGuest}</button>
                  </>
                )}
              </div>
            </fieldset>
            {error && <p className="notice" role="alert">{error}</p>}
            {saved && <p className="notice" role="status">{labels.saved}</p>}
          </form>
        </section>
      )}
    </div>
  )
}
