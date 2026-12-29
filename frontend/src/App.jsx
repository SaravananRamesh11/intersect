import { useEffect, useState } from 'react'
import { api } from './api.js'
import ShopCard from './ShopCard.jsx'

const KEY = 'bdm-code'

function saved() {
  try { return localStorage.getItem(KEY) || '' } catch { return '' }
}

function remember(code) {
  try { localStorage.setItem(KEY, code) } catch { /* private window */ }
}

function formatDate(iso) {
  return new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', {
    weekday: 'long', day: 'numeric', month: 'long',
  })
}

function Skeleton() {
  return (
    <div aria-busy="true">
      <p className="hint">Loading… the first load can take a minute.</p>
      {[0, 1, 2].map((i) => <div key={i} className="card skeleton" />)}
    </div>
  )
}

export default function App() {
  const [meta, setMeta] = useState(null)
  const [code, setCode] = useState(saved)
  const [data, setData] = useState(null)
  const [showAll, setShowAll] = useState(false)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    setError('')
    api('/api/bdms').then(setMeta).catch((e) => setError(e.message))
  }, [attempt])

  useEffect(() => {
    setData(null)
    if (!code) return
    let current = true // ignore a slow reply for a BDM no longer selected
    api(`/api/bdms/${code}/shops`)
      .then((d) => current && setData(d))
      .catch((e) => current && setError(e.message))
    return () => { current = false }
  }, [code, attempt])

  function choose(value) {
    remember(value)
    setShowAll(false)
    setError('')
    setCode(value)
  }

  function toggle() {
    setShowAll(!showAll)
    window.scrollTo(0, 0)
  }

  const list = data && (showAll ? data.all : data.today)

  return (
    <>
      <header className="appbar">
        <div className="wrap">
          <p className="eyebrow">{meta ? formatDate(meta.demo_date) : 'Field visits'}</p>
          <h1>{showAll ? 'All my shops' : "Today's shops"}</h1>
          <select value={code} onChange={(e) => choose(e.target.value)} aria-label="BDM" disabled={!meta}>
            <option value="">Choose your name</option>
            {meta?.bdms.map((b) => (
              <option key={b.code} value={b.code}>{b.name} · {b.territory}</option>
            ))}
          </select>
        </div>
      </header>

      <main className="wrap">
        {error && (
          <div className="card notice" role="alert">
            <p>Cannot reach the server. {error}</p>
            <button className="button primary" onClick={() => setAttempt(attempt + 1)}>Try again</button>
          </div>
        )}
        {!error && (!meta || (code && !data)) && <Skeleton />}
        {!error && meta && !code && (
          <div className="card notice">
            <p>Choose your name to see who to visit today.</p>
          </div>
        )}

        {list && (
          <>
            <p className="hint">
              {showAll ? `${list.length} shops, most urgent first` : `${list.length} visits, most urgent first`}
            </p>
            <ol className="shops">
              {list.map((shop, i) => <ShopCard key={shop.code} shop={shop} rank={i + 1} />)}
            </ol>
            <button className="button" onClick={toggle}>
              {showAll ? "Back to today's shops" : `All my shops (${data.all.length})`}
            </button>
          </>
        )}
      </main>
    </>
  )
}
