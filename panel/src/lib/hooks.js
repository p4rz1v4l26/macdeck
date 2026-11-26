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

// The phone's own battery, where Chrome reports it (Android does). null when it doesn't.
export function usePhoneBattery() {
  const [battery, setBattery] = useState(null)
  useEffect(() => {
    let source
    const read = () => setBattery({ percent: Math.round(source.level * 100), charging: source.charging })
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
