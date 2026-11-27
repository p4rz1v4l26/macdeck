// A stand-in for the MacDeck server, used by the demo build on the website (`npm run build:demo`).
// It answers the same requests with sample data, kept in memory, so the real panel can be tried
// in a browser without a Mac.

const start = Date.now()
const minutes = (n) => new Date(Date.now() + n * 60000)

function at(hours, length) {
  const s = new Date()
  s.setMinutes(0, 0, 0)
  s.setHours(s.getHours() + hours)
  return { start: s.toISOString(), end: new Date(s.getTime() + length * 3600000).toISOString() }
}

const day = (offset) => {
  const d = new Date()
  d.setDate(d.getDate() + offset)
  return d.toISOString().slice(0, 10)
}

const tracks = [
  { title: 'Night Drive', artist: 'The Midnight Hours', album: 'Coastline', duration: 214 },
  { title: 'Paper Lanterns', artist: 'Juniper Lane', album: 'Slow Weather', duration: 187 },
  { title: 'Low Tide', artist: 'Harbour Lights', album: 'Saltwater', duration: 241 },
]

const keys = [
  { id: 'k1', label: 'Safari', icon: 'globe', type: 'app', color: '#0a84ff', on: true },
  { id: 'k2', label: 'VS Code', icon: 'code', type: 'app', color: '#5e5ce6', on: false },
  { id: 'k3', label: 'Terminal', icon: 'terminal', type: 'app', color: '#8e8e93', on: true },
  { id: 'k4', label: 'Claude', icon: 'star', type: 'url', color: '#ff9f0a', on: null },
  { id: 'k5', label: 'Mail', icon: 'mail', type: 'app', color: '#bf5af2', on: false },
  { id: 'k6', label: 'Mute', icon: '', type: 'builtin', builtin: 'mute', color: '#ff375f', on: false },
  { id: 'k7', label: 'Dark mode', icon: '', type: 'builtin', builtin: 'dark_mode', color: '#64d2ff', on: true },
  { id: 'k8', label: 'Screenshot', icon: '', type: 'builtin', builtin: 'screenshot', color: '#30d158', on: null },
  { id: 'k9', label: 'Mission Control', icon: '', type: 'builtin', builtin: 'mission_control', color: '#ffd60a', on: null },
  { id: 'k10', label: 'Sleep display', icon: '', type: 'builtin', builtin: 'sleep_display', color: '#ac8e68', on: null },
].map((k) => ({ folder: '', ...k }))

const state = {
  track: 0,
  playing: true,
  position: 56,
  positionAt: Date.now(),
  volume: 55,
  note: 'Standup moved to 10:30 this week.\nGuest Wi-Fi: ask Dev.',
  todos: [
    { id: 't1', title: 'Ship MacDeck 0.1', done: true },
    { id: 't2', title: 'Record a demo video', done: false },
    { id: 't3', title: 'Charge the mouse', done: false },
  ],
  alerts: [],
  seq: 1,
}

function position() {
  const t = tracks[state.track]
  const p = state.position + (state.playing ? (Date.now() - state.positionAt) / 1000 : 0)
  if (p >= t.duration) {
    state.track = (state.track + 1) % tracks.length
    state.position = 0
    state.positionAt = Date.now()
    return 0
  }
  return p
}

function alert(title, body = '', level = 'info') {
  state.alerts.push({ id: Date.now() + state.seq++, kind: 'demo', level, title, body, at: Date.now() / 1000 })
  state.alerts = state.alerts.slice(-5)
}

function snapshot() {
  const wobble = (base, spread) => Math.max(1, Math.round(base + Math.sin(Date.now() / 7000 + base) * spread))
  return {
    version: 'demo',
    now: Date.now() / 1000,
    local: true,
    shortcuts: keys,
    alerts: state.alerts,
    front: 'Safari',
    idle: 0,
    rest_minutes: 0,
    sound: false,
    media: {
      available: true, ...tracks[state.track], position: position(), playing: state.playing,
      artwork: null, player: 'Spotify', volume: state.volume,
    },
    claude: {
      available: true,
      session: { percent: 62, resets_at: minutes(134).toISOString() },
      week: { percent: 31, resets_at: minutes(60 * 24 * 4 + 360).toISOString() },
    },
    calendar: {
      available: true, notes: [], events: [
        { title: 'Design review', ...at(1, 1), all_day: false, calendar: 'Work', color: '#0a84ff', location: 'Google Meet' },
        { title: 'Lunch with Priya', ...at(3, 1), all_day: false, calendar: 'Home', color: '#30d158', location: 'Cafe Zoe' },
        { title: 'Sprint planning', ...at(20, 1.5), all_day: false, calendar: 'Work', color: '#0a84ff', location: '' },
        { title: 'Gym', ...at(26, 1), all_day: false, calendar: 'Home', color: '#ff9f0a', location: '' },
        { title: 'Mum’s birthday', start: day(2), end: day(3), all_day: true, calendar: 'Home', color: '#ff375f', location: '' },
      ],
    },
    batteries: [
      { name: 'Mac', kind: 'laptop', percent: 90, charging: false },
      { name: 'Keyboard', kind: 'keyboard', percent: 71, charging: null },
      { name: 'Mouse', kind: 'mouse', percent: 20, charging: null },
      { name: 'AirPods Pro', kind: 'headphones', percent: 62, charging: null },
    ],
    system: {
      cpu: wobble(14, 6), cores: [22, 9, 31, 12, 6, 18, 4, 10].map((c, i) => wobble(c, 4 + i)),
      mem: { used: 11.2e9, total: 16e9, percent: 70 }, disk: { used: 312e9, total: 494e9, percent: 63 },
      net: { up: wobble(42000, 20000), down: wobble(380000, 150000) }, battery: { percent: 90, charging: false },
      uptime: Math.round((Date.now() - start) / 1000) + 3 * 86400 + 4 * 3600,
      top: [
        { name: 'Safari', cpu: wobble(9, 3), mem: 1.4e9 }, { name: 'Code Helper', cpu: wobble(6, 2), mem: 980e6 },
        { name: 'Spotify', cpu: 3, mem: 410e6 }, { name: 'WindowServer', cpu: wobble(4, 1), mem: 620e6 },
        { name: 'Finder', cpu: 1, mem: 180e6 }, { name: 'macdeck', cpu: 1, mem: 64e6 },
      ],
    },
    notes: { text: state.note, todos: state.todos, source: 'local', hint: null },
  }
}

const builtinNames = {
  mute: 'Your Mac mutes', dark_mode: 'Your Mac switches dark mode', screenshot: 'Your Mac saves a screenshot',
  mission_control: 'Mission Control opens on your Mac', sleep_display: 'Your Mac’s display goes to sleep',
}

export async function demoApi(path, { method = 'GET', body } = {}) {
  await new Promise((r) => setTimeout(r, 60))
  if (path === 'state') return snapshot()
  if (path === 'demo/alert') {
    alert(body.title, body.body, body.level)
    return { ok: true }
  }

  if (path.startsWith('media/')) {
    const action = path.slice(6)
    position()
    if (action === 'toggle') {
      state.position = position()
      state.positionAt = Date.now()
      state.playing = !state.playing
    } else {
      state.track = (state.track + (action === 'next' ? 1 : tracks.length - 1)) % tracks.length
      state.position = 0
      state.positionAt = Date.now()
      state.playing = true
    }
    return { ok: true }
  }
  if (path === 'volume') {
    state.volume = body.level
    return { ok: true }
  }
  if (path.startsWith('shortcut/')) {
    const key = keys.find((k) => k.id === path.slice(9))
    if (key) {
      if (key.type === 'builtin' && key.on !== null && key.builtin !== 'sleep_display') key.on = !key.on
      const what = key.type === 'builtin' ? builtinNames[key.builtin] : `${key.label} opens on your Mac`
      alert(what, 'This is the demo, so nothing ran.')
    }
    return { ok: true }
  }
  if (path === 'note') {
    state.note = body.text
    return snapshot().notes
  }
  if (path === 'todos') {
    state.todos.push({ id: 't' + Date.now(), title: body.title, done: false })
    return snapshot().notes
  }
  if (path === 'todos/toggle') {
    state.todos = state.todos.map((t) => (t.id === body.id ? { ...t, done: !t.done } : t))
    return snapshot().notes
  }
  if (path === 'todos/clear') {
    state.todos = state.todos.filter((t) => !t.done)
    return snapshot().notes
  }
  if (path === 'config') {
    if (method === 'PUT') return { ok: true }
    return {
      shortcuts: keys.map((k) => ({ ...k, value: k.builtin || k.label })),
      calendar: { apple: true, days: 7, ics: [] },
      alerts: { claude: [75, 90], meeting_minutes: 5, battery: 20, sound: false },
      todos: { source: 'local', list: '' },
      rest_minutes: 10,
      builtins: ['dark_mode', 'launchpad', 'mission_control', 'mute', 'play_pause', 'screenshot', 'sleep_display', 'vol_down', 'vol_up'],
      pair_url: 'Pairing works with MacDeck running on your Mac.',
      pair_qr: '',
    }
  }
  throw Object.assign(new Error('Not in the demo'), { status: 404 })
}
