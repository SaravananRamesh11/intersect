import { Fragment, useEffect, useState } from 'react'
import { api } from './api.js'
import { formatDate, rupees } from './format.js'
import { Skeleton } from './Home.jsx'
import Switch from './Switch.jsx'

const ANSWER_LABELS = {
  holding_back: 'Holding back', walk_ins: 'Walk-ins', grow_sales: 'Grow sales', grow_sales_help: 'Grow sales',
}
const STATUS = { open: 'open', done: 'done', not_done: 'not done', overdue: 'overdue' }
const shortDate = (iso) => formatDate(iso, { day: 'numeric', month: 'short' })

function useLoad(path) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let current = true
    setError('')
    api(path).then((d) => current && setData(d)).catch((e) => current && setError(e.message))
    return () => { current = false }
  }, [path, attempt])
  return { data, error, retry: () => setAttempt((n) => n + 1) }
}

function State({ data, error, retry }) {
  if (error) {
    return (
      <div className="card notice" role="alert">
        <p>{error}</p>
        <button className="button primary" onClick={retry}>Try again</button>
      </div>
    )
  }
  return data ? null : <Skeleton />
}

function Overview({ load, go }) {
  const { data } = load
  const [all, setAll] = useState(false)
  if (!data) return <State {...load} />
  const attention = all ? data.attention : data.attention.slice(0, 6)

  return (
    <>
      <h2 className="heading">This week</h2>
      <div className="card">
        <table className="table">
          <thead>
            <tr><th>BDM</th><th>Visits</th><th>Quiet, not visited</th><th>Help not done</th></tr>
          </thead>
          <tbody>
            {data.bdms.map((b) => (
              <tr key={b.code} className="clickable" onClick={() => go(`/manager/${b.code}`)}>
                <td><button className="name">{b.name}</button><small>{b.territory}</small></td>
                <td>{b.visits} / {b.listed}</td>
                <td>{b.quiet}</td>
                <td className={b.help_not_done ? 'alert' : ''}>{b.help_not_done}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">Visits: shops visited this week / shops listed this week. Tap a BDM for their shops.</p>

      <h2 className="heading">Needs attention</h2>
      <div className="card list">
        {!data.attention.length && <p className="empty">Nothing needs attention yet.</p>}
        {attention.map((a, i) => (
          <button key={i} className="list-row" onClick={() => go(`/manager/${a.bdm_code}`)}>
            <strong>{a.shop}</strong><span>{a.text}</span><small>{a.bdm}</small>
          </button>
        ))}
        {data.attention.length > 6 && (
          <button className="link" onClick={() => setAll(!all)}>
            {all ? 'Show fewer' : `Show all ${data.attention.length}`}
          </button>
        )}
      </div>

      <details className="card duplicates">
        <summary>
          {data.duplicates.possible.length} possible duplicate entries · {data.duplicates.counted_once} sure
          duplicates counted once
        </summary>
        <ul>
          {data.duplicates.possible.map((d) => <li key={d.code}>{d.name} · {d.town} · {d.code}</li>)}
        </ul>
      </details>
    </>
  )
}

function Entered({ code }) {
  const load = useLoad(`/api/manager/shops/${code}`)
  const { data } = load
  if (!data) return <State {...load} />

  return (
    <div className="entered">
      {!data.visits.length && <p>No visit entered in this app yet.</p>}
      {data.visits.map((v) => (
        <div key={v.id} className="entry">
          <p>
            <strong>{shortDate(v.visit_date)}, {v.time}</strong> · {v.bdm} ·{' '}
            <span className={`pill ${v.confirmed ? 'good' : 'warn'}`}>
              {v.confirmed ? 'Confirmed' : `Unconfirmed: ${v.unconfirmed_reason}`}
            </span>
          </p>
          <dl>
            {Object.entries(v.answers).map(([key, value]) => (
              <div key={key}><dt>{ANSWER_LABELS[key] || key}</dt><dd>{value}</dd></div>
            ))}
            <div><dt>Collected</dt><dd>{rupees(v.collected)}</dd></div>
            <div><dt>Order</dt><dd>{v.phones ? `${v.phones} phones, ${rupees(v.order_value)}` : 'No order'}</dd></div>
            <div><dt>Paid now</dt><dd>{rupees(v.paid_now)}</dd></div>
            {data.promises.filter((p) => p.visit_id === v.id).map((p, i) => (
              <div key={i}>
                <dt>Help agreed</dt>
                <dd>
                  {p.help} by {shortDate(p.due_date)} · {STATUS[p.status]}
                  {p.reason && ` (${p.reason})`}
                  {p.note && ` · ${p.note}`}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      ))}
      <p className="old-log">
        Old visit log: {data.log.visits} entries
        {data.log.last_date && `, last on ${shortDate(data.log.last_date)}`}
        {data.log.no_purpose > 0 && `, ${data.log.no_purpose} with no purpose`}. None were confirmed by the owner.
      </p>
    </div>
  )
}

function BdmShops({ load }) {
  const { data } = load
  const [open, setOpen] = useState('')
  const [limit, setLimit] = useState(20)
  if (!data) return <State {...load} />

  return (
    <>
      <p className="hint">Quiet and not visited first, then falling, then the rest. Tap a shop to see what was entered.</p>
      <div className="card">
        <table className="table">
          <thead>
            <tr><th>Shop</th><th>June → July</th><th>Visit this week</th><th>Help</th><th>Due</th></tr>
          </thead>
          <tbody>
            {data.shops.slice(0, limit).map((s) => (
              <Fragment key={s.code}>
                <tr className="clickable" onClick={() => setOpen(open === s.code ? '' : s.code)}>
                  <td>
                    <button className="name" aria-expanded={open === s.code}>{s.name}</button>
                    <small>{s.type}{s.quiet ? ' · Quiet' : ''}</small>
                  </td>
                  <td className={s.july < s.june || s.quiet ? 'down' : ''}>{s.june} → {s.july}</td>
                  <td>
                    {!s.visit && <span className="muted">Not yet</span>}
                    {s.visit?.confirmed && <span className="pill good">Confirmed</span>}
                    {s.visit && !s.visit.confirmed && (
                      <><span className="pill warn">Unconfirmed</span><small>{s.visit.unconfirmed_reason}</small></>
                    )}
                  </td>
                  <td className={s.promise?.status === 'overdue' || s.promise?.status === 'not_done' ? 'alert' : ''}>
                    {s.promise ? <>{s.promise.help}<small>{STATUS[s.promise.status]}</small></> : <span className="muted">–</span>}
                  </td>
                  <td className={s.overdue ? 'alert' : ''}>
                    {s.due ? rupees(s.due) : <span className="muted">–</span>}
                    {s.overdue > 0 && <small>overdue</small>}
                  </td>
                </tr>
                {open === s.code && <tr className="detail"><td colSpan={5}><Entered code={s.code} /></td></tr>}
              </Fragment>
            ))}
          </tbody>
        </table>
      </div>
      {data.shops.length > limit && (
        <button className="button" onClick={() => setLimit(data.shops.length)}>
          Show all {data.shops.length} shops
        </button>
      )}
    </>
  )
}

export default function Manager({ bdm, go }) {
  const load = useLoad(bdm ? `/api/manager/bdms/${bdm}` : '/api/manager')
  const { data } = load

  return (
    <>
      <header className="appbar">
        <div className="wrap wide">
          {bdm
            ? <button className="back" onClick={() => go('/manager')}>← All BDMs</button>
            : <Switch side="manager" go={go} />}
          <p className="eyebrow">{data ? formatDate(data.demo_date) : 'Manager'}</p>
          <h1>{bdm ? data?.bdm.name || 'BDM' : 'All BDMs'}</h1>
          {bdm && data && <p className="sub">{data.bdm.territory} · {data.shops.length} shops</p>}
        </div>
      </header>
      <main className="wrap wide">
        {bdm ? <BdmShops load={load} /> : <Overview load={load} go={go} />}
      </main>
    </>
  )
}
