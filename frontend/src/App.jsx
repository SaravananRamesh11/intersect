import { useEffect, useState } from 'react'
import Home from './Home.jsx'
import Manager from './Manager.jsx'
import Visit from './Visit.jsx'
import { BDM_KEY, store } from './store.js'

export default function App() {
  const [path, setPath] = useState(window.location.pathname)
  const [code, setCode] = useState(() => store.get(BDM_KEY) || '')

  useEffect(() => {
    const onPop = () => setPath(window.location.pathname)
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])

  function go(to) {
    window.history.pushState(null, '', to)
    setPath(to)
    window.scrollTo(0, 0)
  }

  function choose(value) {
    store.set(BDM_KEY, value)
    setCode(value)
  }

  const manager = path.match(/^\/manager(?:\/(\w+))?$/)
  if (manager) return <Manager key={manager[1] || 'all'} bdm={manager[1]} go={go} />

  const outlet = path.match(/^\/visit\/(\w+)$/)?.[1]
  return outlet && code
    ? <Visit key={outlet} bdm={code} outlet={outlet} onBack={() => go('/')} />
    : <Home code={code} go={go} onChoose={choose} onOpen={(shop) => go(`/visit/${shop}`)} />
}
