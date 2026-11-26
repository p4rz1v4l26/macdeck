import BatteryRings from '../components/BatteryRings.jsx'
import Meter from '../components/Meter.jsx'
import { bytes, level, uptime } from '../lib/format.js'

export default function Mac({ data }) {
  const s = data?.system
  if (!s) return <div className="tile message"><p className="quiet">Reading your Mac…</p></div>
  return (
    <>
      <div className="tile cpu">
        <h2>Processor</h2>
        <div className="big">
          {Math.round(s.cpu)}
          <span>%</span>
        </div>
        <div className="bars" aria-hidden="true">
          {s.cores.map((c, i) => (
            <i key={i} className={level(c)} style={{ '--value': Math.max(0.04, c / 100) }} />
          ))}
        </div>
      </div>
      <div className="tile">
        <h2>Memory</h2>
        <div className="line">
          <b>{bytes(s.mem.used)}</b>
          <span>of {bytes(s.mem.total)}</span>
        </div>
        <Meter value={s.mem.percent} label="Memory used" />
        <h2>Storage</h2>
        <div className="line">
          <b>{bytes(s.disk.total - s.disk.used)} free</b>
          <span>of {bytes(s.disk.total)}</span>
        </div>
        <Meter value={s.disk.percent} label="Storage used" />
      </div>
      <div className="tile">
        <h2>Network</h2>
        <div className="line"><span>Down</span><b>{bytes(s.net.down)}/s</b></div>
        <div className="line"><span>Up</span><b>{bytes(s.net.up)}/s</b></div>
        <h2>Awake for</h2>
        <div className="line"><b>{uptime(s.uptime)}</b></div>
      </div>
      <div className="tile power">
        <h2>Batteries</h2>
        <BatteryRings devices={data?.batteries} limit={4} />
      </div>
      <div className="tile processes">
        <h2>Busiest apps</h2>
        <ul>
          {s.top.map((p, i) => (
            <li key={p.name + i}>
              <span>{p.name}</span>
              <small>{bytes(p.mem)}</small>
              <b>{p.cpu.toFixed(0)}%</b>
            </li>
          ))}
        </ul>
      </div>
    </>
  )
}
