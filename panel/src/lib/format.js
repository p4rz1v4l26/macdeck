export function bytes(n) {
  if (n == null) return '–'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  let i = 0
  while (n >= 1024 && i < units.length - 1) {
    n /= 1024
    i++
  }
  return `${n >= 100 || i === 0 ? Math.round(n) : n.toFixed(1)} ${units[i]}`
}

export function trackTime(seconds) {
  const s = Math.max(0, Math.floor(seconds || 0))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export function resetsIn(iso) {
  if (!iso) return ''
  const mins = Math.round((new Date(iso) - Date.now()) / 60000)
  if (mins <= 0) return 'Resetting now'
  if (mins < 60) return `Resets in ${mins} min`
  if (mins < 60 * 24) return `Resets in ${Math.floor(mins / 60)}h ${mins % 60}m`
  return `Resets ${new Date(iso).toLocaleDateString([], { weekday: 'long' })}`
}

export function uptime(seconds) {
  const d = Math.floor(seconds / 86400)
  const h = Math.floor((seconds % 86400) / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m`
}

export function level(percent) {
  return percent >= 90 ? 'hot' : percent >= 70 ? 'warm' : ''
}

// ---- events

export const startOf = (e) => new Date(e.all_day ? e.start + 'T00:00' : e.start)
export const endOf = (e) => new Date(e.all_day ? e.end + 'T00:00' : e.end)
export const upcoming = (events) => (events || []).filter((e) => endOf(e) > Date.now())
export const clockTime = (date) => date.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })

export function dayName(date) {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const diff = Math.round((new Date(date).setHours(0, 0, 0, 0) - today) / 86400000)
  if (diff === 0) return 'Today'
  if (diff === 1) return 'Tomorrow'
  return date.toLocaleDateString([], { weekday: 'long', day: 'numeric', month: 'short' })
}
