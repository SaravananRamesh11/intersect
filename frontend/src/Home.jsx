import { useEffect, useState } from 'react'
import { api } from './api.js'
import { formatDate } from './format.js'
import ShopCard from './ShopCard.jsx'
import Switch from './Switch.jsx'

export function Skeleton() {
  return (
    <div aria-busy="true">
      <p className="hint">Loading… the first load can take a minute.</p>
      {[0, 1, 2].map((i) => <div key={i} className="card skeleton" />)}
    </div>
  )
}

export default function Home({ code, go, onChoose, onOpen }) {
  const [meta, setMeta] = useState(null)
  const [data, setData] = useState(null)
  const [showAll, setShowAll] = useState(false)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [moving, setMoving] = useState(false)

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

  async function nextDay() {
    setMoving(true)
    setError('')
    try {
      await api('/api/next-day', {})
      setAttempt((n) => n + 1) // reload the date and the list
    } catch (e) {
      setError(e.message)
    }
    setMoving(false)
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
          <Switch side="bdm" go={go} />
          <p className="eyebrow">{meta ? formatDate(meta.demo_date) : 'Field visits'}</p>
          <h1>{showAll ? 'All my shops' : "Today's shops"}</h1>
          <select value={code} aria-label="BDM" disabled={!meta}
            onChange={(e) => { setShowAll(false); setError(''); onChoose(e.target.value) }}>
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
            <p>{error}</p>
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
              {list.length} {showAll ? 'shops' : 'visits'}, most urgent first. Tap a shop to visit.
            </p>
            <ol className="shops">
              {list.map((shop, i) => (
                <ShopCard key={shop.code} shop={shop} rank={i + 1} onOpen={() => onOpen(shop.code)} />
              ))}
            </ol>
            <button className="button" onClick={toggle}>
              {showAll ? "Back to today's shops" : `All my shops (${data.all.length})`}
            </button>
          </>
        )}
        {meta && !error && (
          <div className="demo-box">
            <p>Demo only: the date moves by itself each day. Skip ahead here, for everyone.</p>
            <button className="button" disabled={moving} onClick={nextDay}>
              {moving ? 'Moving…' : 'Next day →'}
            </button>
          </div>
        )}
      </main>
    </>
  )
}
