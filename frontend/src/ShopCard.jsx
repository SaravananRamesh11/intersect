const LABELS = {
  overdue_due: 'Payment overdue',
  help_not_done: 'Help not done',
  stopped: 'Stopped billing',
  drop: 'Billing fell',
  unvisited: 'Visit due',
}

export default function ShopCard({ shop, rank, onOpen }) {
  // The server sends "Label: detail"; the label is shown as a tag.
  const [first, ...rest] = shop.reason.split(': ')
  let detail = rest.join(': ') || (shop.reason_key === 'unvisited' ? first : '')
  // The card already shows both months, so say how big the fall is.
  if (shop.reason_key === 'drop') {
    detail = `Down ${shop.june - shop.july} phones (${Math.round((1 - shop.july / shop.june) * 100)}%)`
  }

  return (
    <li>
      <button type="button" className={`card shop ${shop.reason_key}`} onClick={onOpen}>
      <div className="shop-head">
        <span className="rank">{rank}</span>
        <div className="shop-title">
          <h2>{shop.name}</h2>
          <p>{shop.owner_name || 'Owner not recorded'} · {shop.code}</p>
        </div>
      </div>

      <div className="shop-body">
        <dl className="units">
          <div><dt>June</dt><dd>{shop.june}</dd></div>
          <span aria-hidden="true">→</span>
          <div><dt>July</dt><dd className={shop.july < shop.june ? 'down' : ''}>{shop.july}</dd></div>
        </dl>
        <span className="type">{shop.visited_this_week ? '✓ Visited · ' : ''}{shop.type}</span>
      </div>

      <p className="reason">
        <span className="tag">{LABELS[shop.reason_key]}</span>
        {detail && <span>{detail}</span>}
      </p>
      </button>
    </li>
  )
}
