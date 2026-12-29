export default function Switch({ side, go }) {
  return (
    <nav className="switch" aria-label="View">
      <button className={side === 'bdm' ? 'on' : ''} onClick={() => go('/')}>BDM</button>
      <button className={side === 'manager' ? 'on' : ''} onClick={() => go('/manager')}>Manager</button>
    </nav>
  )
}
