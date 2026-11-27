import { useDeviceBattery } from '../lib/hooks.js'
import Icon from './Icon.jsx'

const RADIUS = 20
const CIRCUMFERENCE = 2 * Math.PI * RADIUS
const LOW = 20

function Ring({ device }) {
  const percent = Math.max(0, Math.min(100, device.percent ?? 0))
  const low = percent <= LOW && !device.charging
  const label = `${device.name}: ${percent}%${device.charging ? ', charging' : ''}${device.detail ? ` (${device.detail})` : ''}`
  return (
    <li className={'battery' + (low ? ' low' : '')} title={label}>
      <div className="ring">
        <svg className="gauge" viewBox="0 0 48 48" aria-hidden="true">
          <circle className="track" cx="24" cy="24" r={RADIUS} />
          <circle
            className="level"
            cx="24"
            cy="24"
            r={RADIUS}
            strokeDasharray={CIRCUMFERENCE}
            strokeDashoffset={CIRCUMFERENCE * (1 - percent / 100)}
          />
        </svg>
        <Icon name={device.kind || 'device'} />
      </div>
      <span className="percent">
        {device.charging && <Icon name="bolt" className="charging" />}
        <span className="visually-hidden">{label}</span>
        <span aria-hidden="true">{percent}%</span>
      </span>
    </li>
  )
}

// The Mac and its Bluetooth devices from the server, plus the battery of the device showing the panel.
export default function BatteryRings({ devices, limit = 6 }) {
  const own = useDeviceBattery()
  const all = [...(devices || [])]
  if (own) all.push({ name: 'This device', ...own })
  if (!all.length) return null
  return <ul className="batteries">{all.slice(0, limit).map((d) => <Ring key={d.name} device={d} />)}</ul>
}
