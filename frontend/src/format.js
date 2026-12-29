export const rupees = (n) => `₹${n.toLocaleString('en-IN')}`

export function formatDate(iso, options = { weekday: 'long', day: 'numeric', month: 'long' }) {
  return new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', options)
}
