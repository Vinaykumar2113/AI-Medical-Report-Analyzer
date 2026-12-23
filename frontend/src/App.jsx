import { useCallback, useEffect, useState } from 'react'
import { api, getToken, setToken } from './api'
import Login from './Login'
import ReportView from './ReportView'

export default function App() {
  const [loggedIn, setLoggedIn] = useState(Boolean(getToken()))
  const [history, setHistory] = useState([])
  const [report, setReport] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const logOut = useCallback(() => {
    setToken(null)
    setLoggedIn(false)
    setHistory([])
    setReport(null)
    setError('')
  }, [])

  const run = useCallback(
    async (action) => {
      setBusy(true)
      setError('')
      try {
        await action()
        setHistory(await api('/reports'))
      } catch (e) {
        if (e.status === 401) logOut()
        else setError(e.message)
      } finally {
        setBusy(false)
      }
    },
    [logOut],
  )

  useEffect(() => {
    if (loggedIn) run(async () => {})
  }, [loggedIn, run])

  if (!loggedIn) return <Login onLogin={() => setLoggedIn(true)} />

  function upload(event) {
    const file = event.target.files[0]
    event.target.value = ''
    if (!file) return
    const body = new FormData()
    body.append('file', file)
    run(async () => setReport(await api('/reports', { method: 'POST', body })))
  }

  function remove() {
    if (!window.confirm(`Delete ${report.filename}? This cannot be undone.`)) return
    run(async () => {
      await api(`/reports/${report.id}`, { method: 'DELETE' })
      setReport(null)
    })
  }

  return (
    <>
      <nav className="row">
        <strong>Medical Report Analyzer</strong>
        <button className="link" onClick={logOut}>Log out</button>
      </nav>
      <div className="layout">
        <aside>
          <label className={`upload ${busy ? 'busy' : ''}`}>
            {busy ? 'Working…' : 'Upload a report'}
            <input type="file" accept=".pdf,.png,.jpg,.jpeg" onChange={upload} disabled={busy} />
          </label>
          <small>PDF, PNG or JPG, up to 10 MB</small>
          <h3>Past reports</h3>
          {history.length === 0 && <p className="note">Reports you upload are listed here.</p>}
          <ul>
            {history.map((item) => (
              <li key={item.id}>
                <button
                  className="item"
                  aria-current={report?.id === item.id}
                  onClick={() => run(async () => setReport(await api(`/reports/${item.id}`)))}
                >
                  {item.filename}
                  <small>{new Date(item.created_at).toLocaleDateString()}</small>
                </button>
              </li>
            ))}
          </ul>
        </aside>
        <main>
          {error && <p className="error" role="alert">{error}</p>}
          {report ? (
            <ReportView report={report} onDelete={remove} />
          ) : (
            <p className="empty">Upload a lab report to see its results explained.</p>
          )}
        </main>
      </div>
    </>
  )
}
