import { useState } from 'react'
import { api, setToken } from './api'

export default function Login({ onLogin }) {
  const [isNew, setIsNew] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const email = form.get('email')
    const password = form.get('password')
    setBusy(true)
    setError('')
    try {
      const { access_token } = isNew
        ? await api('/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password }),
          })
        : await api('/login', {
            method: 'POST',
            body: new URLSearchParams({ username: email, password }),
          })
      setToken(access_token)
      onLogin()
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <main className="login">
      <h1>Medical Report Analyzer</h1>
      <p>Upload a lab report and see which results fall outside the ranges printed on it.</p>
      <form onSubmit={submit}>
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            minLength={isNew ? 8 : undefined}
            autoComplete={isNew ? 'new-password' : 'current-password'}
            required
          />
          {isNew && <small>At least 8 characters</small>}
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{isNew ? 'Create account' : 'Log in'}</button>
      </form>
      <button className="link" onClick={() => { setIsNew(!isNew); setError('') }}>
        {isNew ? 'I already have an account' : 'Create an account'}
      </button>
    </main>
  )
}
