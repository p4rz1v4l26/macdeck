import { useEffect, useState } from 'react'
import { local } from '../lib/api.js'
import Icon from './Icon.jsx'

const ICONS = { info: 'info', warn: 'warning', urgent: 'bell' }

function chime() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)()
    ;[0, 0.18].forEach((at, i) => {
      const tone = ctx.createOscillator()
      const gain = ctx.createGain()
      tone.frequency.value = i ? 990 : 740
      gain.gain.setValueAtTime(0.0001, ctx.currentTime + at)
      gain.gain.exponentialRampToValueAtTime(0.15, ctx.currentTime + at + 0.02)
      gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + at + 0.16)
      tone.connect(gain).connect(ctx.destination)
      tone.start(ctx.currentTime + at)
      tone.stop(ctx.currentTime + at + 0.18)
    })
    setTimeout(() => ctx.close(), 800)
  } catch {
    // no audio until the page has been tapped once; the vibration still works
  }
}

// Shows the newest alert the phone hasn't dismissed. Urgent ones stay until tapped.
export default function Banner({ data }) {
  const [seen, setSeen] = useState(() => Number(local.get('seenAlert', '0')))
  const fresh = (data?.alerts || []).filter((a) => a.id > seen && data.now - a.at < 900)
  const top = fresh[fresh.length - 1]

  const dismiss = () => {
    if (!top) return
    setSeen(top.id)
    local.set('seenAlert', String(top.id))
  }

  useEffect(() => {
    if (!top) return
    navigator.vibrate?.([90, 60, 90])
    if (data.sound) chime()
    if (top.level === 'urgent') return
    const t = setTimeout(dismiss, 20000)
    return () => clearTimeout(t)
  }, [top?.id])

  if (!top) return null
  return (
    <button className={'banner ' + top.level} onClick={dismiss} role="alert">
      <Icon name={ICONS[top.level] || 'info'} />
      <span className="text">
        <b>{top.title}</b>
        {top.body && <small>{top.body}</small>}
      </span>
      <span className="dismiss">{fresh.length > 1 ? `${fresh.length - 1} more` : 'Dismiss'}</span>
    </button>
  )
}
