import { useEffect, useState } from 'react'

// Re-renders every `ms` milliseconds; returns the current time.
export function useNow(ms = 1000) {
  const [now, setNow] = useState(Date.now())
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), ms)
    return () => clearInterval(t)
  }, [ms])
  return now
}

// The battery of the device showing the panel, where the browser reports it (Chrome on Android
// does; Safari doesn't). null when it doesn't.
export function useDeviceBattery() {
  const [battery, setBattery] = useState(null)
  useEffect(() => {
    let source
    const kind = Math.min(screen.width, screen.height) >= 600 ? 'tablet' : 'phone'
    const read = () => setBattery({ kind, percent: Math.round(source.level * 100), charging: source.charging })
    navigator
      .getBattery?.()
      .then((b) => {
        source = b
        read()
        b.addEventListener('levelchange', read)
        b.addEventListener('chargingchange', read)
      })
      .catch(() => {})
    return () => {
      source?.removeEventListener('levelchange', read)
      source?.removeEventListener('chargingchange', read)
    }
  }, [])
  return battery
}
