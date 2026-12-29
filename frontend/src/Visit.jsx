import { useEffect, useState } from 'react'
import { api } from './api.js'
import { formatDate, rupees } from './format.js'
import { Skeleton } from './Home.jsx'
import { store } from './store.js'

const EMPTY = {
  answers: {}, followups: {}, agreed: null, help_type: '', help_other: '', help_due: '', help_note: '',
  collected: '', phones: '', order_value: '', paid_now: '',
}

const number = (v) => Number(v || 0)

function toDraft(form, bdm, outlet) {
  return {
    bdm_code: bdm,
    outlet_code: outlet,
    answers: Object.fromEntries(Object.entries(form.answers).filter(([, v]) => v.trim())),
    help: form.agreed
      ? { type: form.help_type, other: form.help_other, due_date: form.help_due, note: form.help_note }
      : null,
    followups: Object.entries(form.followups)
      .filter(([, f]) => f.done !== undefined)
      .map(([id, f]) => ({
        promise_id: Number(id), done: f.done,
        reason: f.done ? '' : f.reason || '', new_date: f.done ? null : f.new_date || null,
      })),
    collected: number(form.collected),
    phones: number(form.phones),
    order_value: number(form.order_value),
    paid_now: number(form.paid_now),
  }
}

const Problem = ({ text }) => (text ? <p className="problem">{text}</p> : null)

// "Not done" needs a reason and a new date.
function followUpProblems(id, f, today) {
  const found = {}
  if (f.done === false) {
    if (!f.reason?.trim()) found[`reason-${id}`] = 'Say why it was not done.'
    if (!f.new_date) found[`date-${id}`] = 'Choose a new date.'
    else if (f.new_date < today) found[`date-${id}`] = 'The date cannot be in the past.'
  }
  return found
}

// Everything that must be filled in before a code goes to the owner.
// Returns { field: message }; an empty object means ready.
function findProblems(form, info) {
  const found = {}
  for (const p of info.promises) {
    const f = form.followups[p.id] || {}
    if (f.done === undefined) found[`done-${p.id}`] = 'Mark it done or not done.'
    Object.assign(found, followUpProblems(p.id, f, info.demo_date))
  }
  for (const item of info.checklist) {
    const typed = item.key !== 'last_month' && (item.kind === 'text' || item.kind === 'text_help')
    if (typed && !form.answers[item.key]?.trim()) found[item.key] = 'Write a short note.'
    if (item.kind === 'help' || item.kind === 'text_help') {
      if (form.agreed === null) found.agreed = 'Choose Yes or No.'
      if (form.agreed) {
        if (!form.help_type) found.help_type = 'Choose the help.'
        if (form.help_type === 'Other' && !form.help_other.trim()) found.help_other = 'Describe the help.'
        if (!form.help_due) found.help_due = 'Choose a date.'
        else if (form.help_due < info.demo_date) found.help_due = 'The date cannot be in the past.'
      }
    }
  }
  if (info.due && form.collected === '') found.collected = 'Enter the amount, or 0 if nothing was collected.'
  else if (number(form.collected) > info.due) found.collected = `Only ${rupees(info.due)} is due.`

  if (form.phones === '') found.phones = 'Enter a number, or 0.'
  if (form.order_value === '') found.order_value = 'Enter an amount, or 0.'
  if (form.phones !== '' && form.order_value !== '') {
    if (number(form.phones) && !number(form.order_value)) found.order_value = 'Enter the value of this order.'
    if (!number(form.phones) && number(form.order_value)) found.phones = 'Enter how many phones.'
  }
  if (number(form.order_value) && form.paid_now === '') found.paid_now = 'Enter the amount, or 0.'
  else if (number(form.paid_now) > number(form.order_value)) found.paid_now = 'Cannot be more than the order value.'
  return found
}

function Amount({ label, value, onChange, disabled, problem }) {
  return (
    <label className="field">
      <span>{label}</span>
      <input inputMode="numeric" value={value} disabled={disabled} placeholder={disabled ? "0" : "0 if none"} maxLength={9}
        aria-invalid={!!problem} onChange={(e) => onChange(e.target.value.replace(/\D/g, ''))} />
      <Problem text={problem} />
    </label>
  )
}

// Help agreed on an earlier visit. It is not one of the five checklist items.
function FollowUp({ promise, form, set, today, problems }) {
  const f = form.followups[promise.id] || {}
  const update = (changes) => set({ followups: { ...form.followups, [promise.id]: { ...f, ...changes } } })
  const overdue = promise.due_date < today

  return (
    <section className="card section earlier">
      <p className="eyebrow-dark">Agreed earlier</p>
      <h2>{promise.help}</h2>
      <p className="hint">
        Due {formatDate(promise.due_date, { day: 'numeric', month: 'short' })}
        {overdue && <span className="overdue-tag">Overdue</span>}
        {promise.note && ` · ${promise.note}`}
      </p>
      {promise.reason && <p className="hint">Last time not done: {promise.reason}</p>}
      <div className="segmented">
        {[['Done', true], ['Not done', false]].map(([text, value]) => (
          <button key={text} type="button" className={f.done === value ? 'on' : ''}
            aria-pressed={f.done === value} onClick={() => update({ done: value })}>{text}</button>
        ))}
      </div>
      <Problem text={problems[`done-${promise.id}`]} />
      {f.done === false && (
        <>
          <label className="field">
            <span>Why not?</span>
            <input value={f.reason || ''} maxLength={200} onChange={(e) => update({ reason: e.target.value })} />
            <Problem text={problems[`reason-${promise.id}`]} />
          </label>
          <label className="field">
            <span>New date</span>
            <input type="date" value={f.new_date || ''} min={today}
              onChange={(e) => update({ new_date: e.target.value })} />
            <Problem text={problems[`date-${promise.id}`]} />
          </label>
        </>
      )}
    </section>
  )
}

function HelpFields({ form, set, types, today, problems }) {
  return (
    <div className="help">
      <p className="question">Did you agree on any help?</p>
      <div className="segmented">
        {[['No', false], ['Yes', true]].map(([text, value]) => (
          <button key={text} type="button" className={form.agreed === value ? 'on' : ''}
            aria-pressed={form.agreed === value} onClick={() => set({ agreed: value })}>{text}</button>
        ))}
      </div>
      <Problem text={problems.agreed} />
      {form.agreed && (
        <>
          <label className="field">
            <span>What help?</span>
            <select value={form.help_type} onChange={(e) => set({ help_type: e.target.value })}>
              <option value="">Choose</option>
              {types.map((t) => <option key={t}>{t}</option>)}
            </select>
            <Problem text={problems.help_type} />
          </label>
          {form.help_type === 'Other' && (
            <label className="field">
              <span>Describe it</span>
              <input value={form.help_other} maxLength={200}
                onChange={(e) => set({ help_other: e.target.value })} />
              <Problem text={problems.help_other} />
            </label>
          )}
          <label className="field">
            <span>Done by</span>
            <input type="date" value={form.help_due} min={today}
              onChange={(e) => set({ help_due: e.target.value })} />
            <Problem text={problems.help_due} />
          </label>
          <label className="field">
            <span>Note (optional)</span>
            <input value={form.help_note} maxLength={500}
              onChange={(e) => set({ help_note: e.target.value })} />
          </label>
        </>
      )}
    </div>
  )
}

const MONTHS = ['February', 'March', 'April', 'May', 'June', 'July']
const phones = (n) => `${n} ${n === 1 ? 'phone' : 'phones'}`

// A summary written from billing, so the BDM reads it and types nothing.
function summarise(june, july, history) {
  const percent = june ? ` (${Math.round((Math.abs(july - june) / june) * 100)}%)` : ''
  const lines = []
  if (july && june && july < june) lines.push(`Billed ${phones(july)} in July, down ${june - july}${percent} from ${june} in June.`)
  else if (july && june && july > june) lines.push(`Billed ${phones(july)} in July, up ${july - june}${percent} from ${june} in June.`)
  else if (july && june) lines.push(`Billed ${phones(july)} in July, the same as June.`)
  else if (july) lines.push(`Billed ${phones(july)} in July, after nothing in June.`)
  else if (june) lines.push(`Billed nothing in July, after ${phones(june)} in June.`)
  else lines.push('Billed nothing in June or July.')

  if (history) { // Feb to Jul
    const last = history.findLastIndex((n) => n > 0)
    if (last === -1) lines.push('No billing on record since February.')
    else {
      if (!june && !july) lines.push(`Last billed in ${MONTHS[last]}: ${phones(history[last])}.`)
      const average = Math.round(history.reduce((a, b) => a + b, 0) / history.length)
      lines.push(`Six-month average: ${phones(average)} a month.`)
    }
  }
  return lines
}

function Performance({ june, july, history }) {
  const tone = july < june || (!june && !july) ? 'bad' : july > june ? 'good' : ''
  const [headline, ...rest] = summarise(june, july, history)
  return (
    <div className="performance">
      <dl className="units">
        <div><dt>June</dt><dd>{june}</dd></div>
        <span aria-hidden="true">→</span>
        <div><dt>July</dt><dd>{july}</dd></div>
      </dl>
      <p className={`verdict ${tone}`}>{headline}</p>
      {rest.map((line) => <p key={line} className="detail">{line}</p>)}
    </div>
  )
}

function Item({ item, number: n, form, set, info, problems }) {
  // Decided by the key, so it is never a text box, whatever the server sends.
  const performance = item.key === 'last_month'
  const text = !performance && (item.kind === 'text' || item.kind === 'text_help')
  return (
    <section className="card section">
      <h2><span className="step">{n}</span>{item.label}</h2>
      {performance && <Performance june={info.outlet.june} july={info.outlet.july} history={info.outlet.history} />}
      {text && (
        <textarea rows={2} maxLength={500} placeholder={item.hint} aria-label={item.label}
          aria-invalid={!!problems[item.key]} value={form.answers[item.key] || ''}
          onChange={(e) => set({ answers: { ...form.answers, [item.key]: e.target.value } })} />
      )}
      {text && <Problem text={problems[item.key]} />}
      {(item.kind === 'help' || item.kind === 'text_help') && (
        <HelpFields form={form} set={set} types={info.help_types} today={info.demo_date} problems={problems} />
      )}
      {item.kind === 'collect' && (
        <>
          <p className="hint">
            {info.due ? `${rupees(info.due)} due from orders in this app.` : 'Nothing due from orders in this app.'}
            {info.overdue > 0 && <span className="overdue-tag">{rupees(info.overdue)} overdue</span>}
          </p>
          <Amount label="Due collected (₹)" value={form.collected} disabled={!info.due}
            onChange={(v) => set({ collected: v })} problem={problems.collected} />
        </>
      )}
      {item.kind === 'order' && (
        <div className="grid">
          <Amount label="Phones ordered" value={form.phones} onChange={(v) => set({ phones: v })} problem={problems.phones} />
          <Amount label="Order value (₹)" value={form.order_value} onChange={(v) => set({ order_value: v })} problem={problems.order_value} />
          <Amount label="Paid now (₹)" value={form.paid_now} onChange={(v) => set({ paid_now: v })} problem={problems.paid_now} />
          <p className="total">
            <span>New due</span>
            <strong>{rupees(Math.max(0, number(form.order_value) - number(form.paid_now)))}</strong>
          </p>
        </div>
      )}
    </section>
  )
}

export default function Visit({ bdm, outlet, onBack }) {
  const [info, setInfo] = useState(null)
  const [form, setForm] = useState(EMPTY)
  const [message, setMessage] = useState(null) // the owner's code, once sent
  const [popup, setPopup] = useState(false)
  const [code, setCode] = useState('')
  const [reason, setReason] = useState('')
  const [askReason, setAskReason] = useState(false)
  const [error, setError] = useState('')
  const [checked, setChecked] = useState(false) // show problems after the first try
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState(null)

  const key = info && `draft:${bdm}:${outlet}:${info.demo_date}`

  function load() {
    setError('')
    api(`/api/bdms/${bdm}/outlets/${outlet}`)
      .then((data) => {
        const draft = { ...EMPTY, ...store.get(`draft:${bdm}:${outlet}:${data.demo_date}`) }
        delete draft.answers.last_month // no longer typed; drop it from older drafts
        setForm(draft)
        setReason(data.outlet.phone ? '' : 'No phone')
        setInfo(data)
      })
      .catch((e) => setError(e.message))
  }

  useEffect(load, [bdm, outlet])

  function set(changes) {
    const next = { ...form, ...changes }
    setForm(next)
    store.set(key, next)
    setMessage(null) // any edit cancels the code
    setCode('')
    setError('')
  }

  async function run(action) {
    setBusy(true)
    setError('')
    try { await action() } catch (e) { setError(e.message) }
    setBusy(false)
  }

  function ready() {
    const unfinished = Object.entries(form.followups)
      .some(([id, f]) => Object.keys(followUpProblems(id, f, info.demo_date)).length)
    if (unfinished) {
      setChecked(true)
      setError('For help not done, give the reason and a new date.')
      return false
    }
    if (form.agreed && (!form.help_type || !form.help_due)) {
      setError('Choose the help and the date it will be done by.')
      return false
    }
    return true
  }

  const problems = checked && info ? findProblems(form, info) : {}

  function sendCode() {
    setChecked(true)
    const count = Object.keys(findProblems(form, info)).length
    if (count) {
      setError(`Fill in ${count} more ${count === 1 ? 'field' : 'fields'} before sending the code.`)
      // wait for the messages to appear, then go to the first one
      setTimeout(() => document.querySelector('.problem')?.scrollIntoView({ block: 'center', behavior: 'smooth' }), 0)
      return
    }
    run(async () => {
      setMessage(await api('/api/visits/code', toDraft(form, bdm, outlet)))
      setCode('')
      setPopup(true)
    })
  }

  function save(confirm) {
    if (!ready()) return
    run(async () => {
      const draft = toDraft(form, bdm, outlet)
      const saved = await api('/api/visits', confirm
        ? { draft, code_id: message.code_id, code }
        : { draft, reason })
      store.remove(key)
      setResult(saved)
      window.scrollTo(0, 0)
    })
  }

  const shop = info?.outlet

  return (
    <>
      <header className="appbar">
        <div className="wrap">
          <button className="back" onClick={onBack}>← Today's shops</button>
          <h1>{shop ? shop.name : 'Visit'}</h1>
          {shop && <p className="sub">{shop.type} · {shop.owner_name || 'Owner not recorded'} · {shop.code}</p>}
        </div>
      </header>

      <main className="wrap">
        {!info && !error && <Skeleton />}
        {!info && error && (
          <div className="card notice" role="alert">
            <p>{error}</p>
            <button className="button primary" onClick={load}>Try again</button>
          </div>
        )}

        {result && (
          <div className="card notice">
            <p className={`badge ${result.confirmed ? 'good' : 'warn'}`}>
              {result.confirmed ? '✓ Confirmed by owner' : 'Saved as Unconfirmed'}
            </p>
            <p>Visit saved. Total due now {rupees(result.total_due)}.</p>
            <button className="button primary" onClick={onBack}>Next shop</button>
          </div>
        )}

        {info && !result && info.saved && (
          <div className="card notice">
            <p>Today's visit to this shop is already saved
              ({info.saved.confirmed ? 'Confirmed' : 'Unconfirmed'}).</p>
            <button className="button primary" onClick={onBack}>Back to the list</button>
          </div>
        )}

        {info && !result && !info.saved && (
          <>
            {info.promises.map((p) => (
              <FollowUp key={p.id} promise={p} form={form} set={set} today={info.demo_date}
                problems={problems} />
            ))}

            {info.checklist.map((item, i) => (
              <Item key={item.key} item={item} number={i + 1} form={form} set={set} info={info}
                problems={problems} />
            ))}

            <section className="card section">
              <h2>Owner confirmation</h2>
              <p className="hint">
                {shop.phone ? `A 4-digit code goes to ${shop.phone}.` : 'No phone number on record for this owner.'}
              </p>
              {error && <p className="error" role="alert">{error}</p>}

              {!message && (
                <button className="button primary" disabled={busy || !shop.phone} onClick={sendCode}>
                  {busy ? 'Please wait…' : 'Send code to owner'}
                </button>
              )}
              {message && (
                <>
                  <label className="field">
                    <span>Code from the owner</span>
                    <input className="code" inputMode="numeric" autoComplete="one-time-code" maxLength={4}
                      value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} />
                  </label>
                  <button className="button primary" disabled={busy || code.length !== 4}
                    onClick={() => save(true)}>Confirm</button>
                  <div className="row">
                    <button className="link" onClick={() => setPopup(true)}>Show owner's message</button>
                    <button className="link" disabled={busy} onClick={sendCode}>Send a new code</button>
                  </div>
                </>
              )}

              {!askReason && shop.phone && (
                <button className="link" onClick={() => setAskReason(true)}>No code: save as Unconfirmed</button>
              )}
              {(askReason || !shop.phone) && (
                <div className="unconfirmed">
                  <label className="field">
                    <span>Why is there no code?</span>
                    <select value={reason} onChange={(e) => setReason(e.target.value)}>
                      <option value="">Choose a reason</option>
                      {info.reasons.map((r) => <option key={r}>{r}</option>)}
                    </select>
                  </label>
                  <button className="button" disabled={busy || !reason} onClick={() => save(false)}>
                    Save as Unconfirmed
                  </button>
                </div>
              )}
            </section>
          </>
        )}
      </main>

      {popup && message && (
        <div className="overlay" role="dialog" aria-modal="true" aria-label="Owner's phone (demo)">
          <div className="phone">
            <p className="demo">DEMO: message on owner's phone</p>
            <p className="hint">To {message.phone} · {message.shop}</p>
            <dl>
              {message.lines.map(([label, value]) => (
                <div key={label}><dt>{label}</dt><dd>{value}</dd></div>
              ))}
            </dl>
            <p className="hint">If this is correct, tell the BDM this code:</p>
            <p className="big-code">{message.code}</p>
            <button className="button primary" onClick={() => setPopup(false)}>Close</button>
          </div>
        </div>
      )}
    </>
  )
}
