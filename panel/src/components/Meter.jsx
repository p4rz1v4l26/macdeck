import { level } from '../lib/format.js'

export default function Meter({ value, label, warn = true }) {
  const clamped = Math.min(100, Math.max(0, value || 0))
  return (
    <div className="meter" role="meter" aria-label={label} aria-valuenow={Math.round(clamped)} aria-valuemin="0" aria-valuemax="100">
      <i className={warn ? level(clamped) : ''} style={{ '--value': clamped / 100 }} />
    </div>
  )
}
