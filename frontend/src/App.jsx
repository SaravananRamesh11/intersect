import { useEffect, useState } from 'react'
import { api } from './api.js'

export default function App() {
  const [health, setHealth] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api('/api/health').then(setHealth).catch((e) => setError(e.message))
  }, [])

  return (
    <main>
      <h1>BDM field tool</h1>
      {error && <p role="alert">Cannot reach the server: {error}</p>}
      {!error && !health && <p>Connecting… the first load can take a minute.</p>}
      {health && (
        <p>
          Connected. Demo date {health.demo_date}: {health.bdms} BDMs, {health.outlets} outlets.
        </p>
      )}
    </main>
  )
}
