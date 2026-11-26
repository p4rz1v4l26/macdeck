import { resetsIn } from '../lib/format.js'
import { useNow } from '../lib/hooks.js'
import Meter from './Meter.jsx'

export default function ClaudeUsage({ usage, sideBySide }) {
  useNow(30000)
  if (!usage) return <p className="quiet">Checking Claude usage…</p>
  if (!usage.available) return <p className="quiet">{usage.hint}</p>
  const windows = [
    ['This session', usage.session],
    ['This week', usage.week],
  ].filter(([, w]) => w)
  if (!windows.length) return <p className="quiet">This account reports no usage limits.</p>
  return (
    <div className={'usage' + (sideBySide ? ' side-by-side' : '')}>
      {windows.map(([name, w]) => (
        <div key={name}>
          <div className="line">
            <span>{name}</span>
            <b>{w.percent}% used</b>
          </div>
          <Meter value={w.percent} label={`${name}: ${w.percent}% used`} />
          <small>{resetsIn(w.resets_at)}</small>
        </div>
      ))}
    </div>
  )
}
