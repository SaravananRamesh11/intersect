const BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export async function api(path, options) {
  const res = await fetch(BASE + path, options)
  if (!res.ok) throw new Error(`Server error ${res.status}`)
  return res.json()
}
