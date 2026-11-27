import { useEffect, useState } from 'react'
import Icon, { ICON_NAMES } from '../components/Icon.jsx'
import KeyFace from '../components/KeyFace.jsx'
import { api } from '../lib/api.js'
import { autoFullscreen, setAutoFullscreen } from '../lib/fullscreen.js'
import { THEMES } from '../themes.js'

const KINDS = [
  { id: 'app', name: 'Open app', hint: 'App name, for example Safari' },
  { id: 'url', name: 'Open link', hint: 'https://…' },
  { id: 'keys', name: 'Press keys', hint: 'cmd+shift+4' },
  { id: 'shell', name: 'Run command', hint: 'say hello' },
  { id: 'macro', name: 'Run steps', hint: 'app:Safari; wait:1; keys:cmd+l' },
  { id: 'builtin', name: 'Built-in action', hint: '' },
]

const BUILTIN_NAMES = {
  mute: 'Mute or unmute',
  vol_up: 'Volume up',
  vol_down: 'Volume down',
  dark_mode: 'Switch dark mode',
  screenshot: 'Screenshot to Desktop',
  mission_control: 'Mission Control',
  launchpad: 'Launchpad',
  sleep_display: 'Sleep display',
  play_pause: 'Play or pause',
}

const NEW_KEY = { icon: '', label: 'New key', type: 'app', value: '', color: '#0a84ff', folder: '' }

function ThemePicker({ theme, setTheme }) {
  const [full, setFull] = useState(autoFullscreen())
  return (
    <section className="tile">
      <h2>Theme</h2>
      <div className="themes">
        {THEMES.map((t) => (
          <button key={t.id} className="swatch" data-theme={t.id} onClick={() => setTheme(t.id)} aria-pressed={theme === t.id}>
            <span className="chips"><i /><i /><i /></span>
            <b>{t.name}</b>
            <small>{t.note}</small>
          </button>
        ))}
      </div>
      <label className="check">
        <input
          type="checkbox"
          checked={full}
          onChange={(e) => {
            setFull(e.target.checked)
            setAutoFullscreen(e.target.checked)
          }}
        />
        Open full screen on this device
      </label>
      <p className="quiet">
        Phones and tablets only allow full screen after a tap, so the panel asks for one when it opens. On an iPhone or
        iPad, use Share → Add to Home Screen instead. Turn this off on a device you
        also use as a normal browser.
      </p>
    </section>
  )
}

function KeyRow({ k, builtins, onChange, onMove, onRemove }) {
  const kind = KINDS.find((x) => x.id === k.type)
  return (
    <li>
      <span className="preview" aria-hidden="true"><KeyFace k={k} /></span>
      <input className="icon-field" list="icon-names" value={k.icon} placeholder="Auto" onChange={(e) => onChange({ icon: e.target.value })} aria-label="Icon: a name from the list, an emoji, or blank for automatic" />
      <input value={k.label} onChange={(e) => onChange({ label: e.target.value })} aria-label="Name" />
      <select value={k.type} onChange={(e) => onChange({ type: e.target.value, value: e.target.value === 'builtin' ? 'mute' : '' })} aria-label="What it does">
        {KINDS.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
      </select>
      {k.type === 'builtin' ? (
        <select className="wide" value={k.value} onChange={(e) => onChange({ value: e.target.value })} aria-label="Action">
          {builtins.map((b) => <option key={b} value={b}>{BUILTIN_NAMES[b] || b}</option>)}
        </select>
      ) : (
        <input className="wide" value={k.value} placeholder={kind?.hint} onChange={(e) => onChange({ value: e.target.value })} aria-label="Target" />
      )}
      <input className="folder" value={k.folder || ''} placeholder="Folder" onChange={(e) => onChange({ folder: e.target.value })} aria-label="Folder" />
      <input type="color" value={k.color} onChange={(e) => onChange({ color: e.target.value })} aria-label="Colour" />
      <button className="square" onClick={() => onMove(-1)} aria-label="Move up"><Icon name="up" /></button>
      <button className="square" onClick={() => onMove(1)} aria-label="Move down"><Icon name="down" /></button>
      <button className="square" onClick={onRemove} aria-label="Remove key"><Icon name="close" /></button>
    </li>
  )
}

export default function Settings({ data, theme, setTheme }) {
  const [cfg, setCfg] = useState(null)
  const [status, setStatus] = useState('')
  const onMac = data?.local

  useEffect(() => {
    if (onMac) api('config').then(setCfg).catch(() => {})
  }, [onMac])

  const set = (patch) => setCfg((c) => ({ ...c, ...patch }))
  const setKey = (i, patch) => set({ shortcuts: cfg.shortcuts.map((k, j) => (j === i ? { ...k, ...patch } : k)) })
  const moveKey = (i, by) => {
    const keys = [...cfg.shortcuts]
    const j = i + by
    if (j < 0 || j >= keys.length) return
    ;[keys[i], keys[j]] = [keys[j], keys[i]]
    set({ shortcuts: keys })
  }
  const setCalendar = (patch) => set({ calendar: { ...cfg.calendar, ...patch } })
  const setLink = (i, patch) => setCalendar({ ics: cfg.calendar.ics.map((l, j) => (j === i ? { ...l, ...patch } : l)) })
  const setAlerts = (patch) => set({ alerts: { ...cfg.alerts, ...patch } })
  const setTodos = (patch) => set({ todos: { ...cfg.todos, ...patch } })

  const flash = (message) => {
    setStatus(message)
    setTimeout(() => setStatus(''), 3000)
  }

  const save = async () => {
    setStatus('Saving…')
    try {
      const { shortcuts, calendar, alerts, todos, rest_minutes } = cfg
      await api('config', { method: 'PUT', body: { shortcuts, calendar, alerts, todos, rest_minutes } })
      setCfg(await api('config'))
      flash('Saved')
    } catch (e) {
      flash(e.message)
    }
  }

  const download = () => {
    const { shortcuts, calendar, alerts, todos, rest_minutes } = cfg
    const blob = new Blob([JSON.stringify({ shortcuts, calendar, alerts, todos, rest_minutes }, null, 2)], { type: 'application/json' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = 'macdeck-settings.json'
    a.click()
  }

  const restore = async (file) => {
    if (!file) return
    try {
      set(JSON.parse(await file.text()))
      flash('Loaded. Save changes to keep it.')
    } catch {
      flash("That file isn’t a MacDeck settings file.")
    }
  }

  return (
    <div className="settings no-swipe">
      <ThemePicker theme={theme} setTheme={setTheme} />

      {!onMac && (
        <section className="tile">
          <h2>Keys, alerts and calendars</h2>
          <p className="quiet">
            Change these on your Mac at localhost:8765, or with this device connected by USB. Over Wi-Fi a device can press
            keys but never change what they do.
          </p>
        </section>
      )}

      {onMac && cfg && (
        <>
          <section className="tile">
            <h2>Keys</h2>
            <datalist id="icon-names">{ICON_NAMES.map((n) => <option key={n} value={n} />)}</datalist>
            <ul className="rows">
              {cfg.shortcuts.map((k, i) => (
                <KeyRow
                  key={k.id || i}
                  k={k}
                  builtins={cfg.builtins}
                  onChange={(patch) => setKey(i, patch)}
                  onMove={(by) => moveKey(i, by)}
                  onRemove={() => set({ shortcuts: cfg.shortcuts.filter((_, j) => j !== i) })}
                />
              ))}
            </ul>
            <button className="btn secondary" onClick={() => set({ shortcuts: [...cfg.shortcuts, { ...NEW_KEY }] })}>Add key</button>
            <p className="quiet tip">
              Leave the icon on Auto to use the app’s or website’s own icon. Keys with the same folder name are grouped, and a
              folder named after an app moves to the front while you use that app. Mute, dark mode, play and app keys fill in
              while they are on.
            </p>
          </section>

          <section className="tile">
            <h2>Alerts</h2>
            <div className="fields">
              <label>
                Warn when Claude usage reaches (%)
                <input value={String(cfg.alerts.claude)} onChange={(e) => setAlerts({ claude: e.target.value })} placeholder="75, 90" />
              </label>
              <label>
                Warn before a meeting (minutes, 0 for never)
                <input type="number" min="0" max="120" value={cfg.alerts.meeting_minutes} onChange={(e) => setAlerts({ meeting_minutes: e.target.value })} />
              </label>
              <label>
                Warn when the Mac’s battery drops to (%, 0 for never)
                <input type="number" min="0" max="100" value={cfg.alerts.battery} onChange={(e) => setAlerts({ battery: e.target.value })} />
              </label>
              <label>
                Go dark after the Mac is idle for (minutes, 0 for never)
                <input type="number" min="0" max="240" value={cfg.rest_minutes} onChange={(e) => set({ rest_minutes: e.target.value })} />
              </label>
            </div>
            <label className="check">
              <input type="checkbox" checked={cfg.alerts.sound} onChange={(e) => setAlerts({ sound: e.target.checked })} />
              Play a short sound on the panel with each alert
            </label>
          </section>

          <section className="tile">
            <h2>To-dos</h2>
            <div className="fields">
              <label>
                Keep to-dos in
                <select value={cfg.todos.source} onChange={(e) => setTodos({ source: e.target.value })}>
                  <option value="local">MacDeck</option>
                  <option value="reminders">Apple Reminders</option>
                </select>
              </label>
              {cfg.todos.source === 'reminders' && (
                <label>
                  Reminders list (blank for your default list)
                  <input value={cfg.todos.list} onChange={(e) => setTodos({ list: e.target.value })} placeholder="Reminders" />
                </label>
              )}
            </div>
          </section>

          <section className="tile">
            <h2>Calendars</h2>
            <label className="check">
              <input type="checkbox" checked={cfg.calendar.apple} onChange={(e) => setCalendar({ apple: e.target.checked })} />
              Show Apple Calendar, including every account added to the Calendar app
            </label>
            <p className="quiet">
              For a Google Calendar, paste its secret address in iCal format, from Google Calendar’s settings for that
              calendar, under Integrate calendar.
            </p>
            <ul className="rows">
              {cfg.calendar.ics.map((link, i) => (
                <li key={i}>
                  <input value={link.name} placeholder="Name" onChange={(e) => setLink(i, { name: e.target.value })} aria-label="Calendar name" />
                  <input className="wide" value={link.url} placeholder="https://calendar.google.com/calendar/ical/…/basic.ics" onChange={(e) => setLink(i, { url: e.target.value })} aria-label="Calendar link" />
                  <button className="square" onClick={() => setCalendar({ ics: cfg.calendar.ics.filter((_, j) => j !== i) })} aria-label="Remove calendar"><Icon name="close" /></button>
                </li>
              ))}
            </ul>
            <button className="btn secondary" onClick={() => setCalendar({ ics: [...cfg.calendar.ics, { name: 'Google', url: '' }] })}>Add calendar link</button>
          </section>

          <section className="tile save-bar">
            <button className="btn" onClick={save}>Save changes</button>
            <button className="btn secondary" onClick={download}>Download settings</button>
            <label className="btn secondary file">
              Load settings
              <input type="file" accept="application/json" onChange={(e) => restore(e.target.files[0])} />
            </label>
            <span className="quiet" role="status">{status}</span>
          </section>

          <section className="tile pair">
            <div className="qr" dangerouslySetInnerHTML={{ __html: cfg.pair_qr }} />
            <div>
              <h2>Pair a phone or tablet over Wi-Fi</h2>
              <p className="quiet">Scan this with the device’s camera while it’s on the same Wi-Fi.</p>
              <p className="url">{cfg.pair_url}</p>
            </div>
          </section>
        </>
      )}
    </div>
  )
}
