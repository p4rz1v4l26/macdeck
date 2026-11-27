import { useCallback, useEffect, useRef, useState } from 'react'
import Banner from './components/Banner.jsx'
import Icon from './components/Icon.jsx'
import RestScreen from './components/RestScreen.jsx'
import StartScreen from './components/StartScreen.jsx'
import { api, DEMO, local } from './lib/api.js'
import { useAutoFullscreen } from './lib/fullscreen.js'
import Calendar from './pages/Calendar.jsx'
import Home from './pages/Home.jsx'
import Keys from './pages/Keys.jsx'
import Mac from './pages/Mac.jsx'
import Music from './pages/Music.jsx'
import Notes from './pages/Notes.jsx'
import Settings from './pages/Settings.jsx'

const PAGES = [
  { id: 'home', label: 'Home' },
  { id: 'music', label: 'Music' },
  { id: 'keys', label: 'Keys' },
  { id: 'mac', label: 'Mac' },
  { id: 'calendar', label: 'Calendar' },
  { id: 'notes', label: 'Notes' },
  { id: 'settings', label: 'Settings' },
]

const DISCONNECTED = {
  401: 'This device isn’t paired yet. Scan the QR code shown on your Mac.',
  other: 'Can’t reach your Mac. Check that MacDeck is running and this device is on the same Wi-Fi or plugged in.',
}

// Keep the screen on where the browser allows it (it needs a secure page: USB, or the Mac itself).
function useWakeLock() {
  useEffect(() => {
    if (DEMO) return
    let lock
    const grab = async () => {
      try {
        lock = await navigator.wakeLock?.request('screen')
      } catch {
        // not allowed here; the phone's own screen-timeout setting applies
      }
    }
    const again = () => !document.hidden && grab()
    grab()
    document.addEventListener('visibilitychange', again)
    return () => {
      document.removeEventListener('visibilitychange', again)
      lock?.release?.()
    }
  }, [])
}

function useSwipe(step) {
  const start = useRef(null)
  return {
    onTouchStart: (e) => {
      if (e.target.closest('input, select, textarea, .no-swipe')) return
      start.current = { x: e.touches[0].clientX, y: e.touches[0].clientY }
    },
    onTouchEnd: (e) => {
      if (!start.current) return
      const dx = e.changedTouches[0].clientX - start.current.x
      const dy = e.changedTouches[0].clientY - start.current.y
      start.current = null
      if (Math.abs(dx) > 70 && Math.abs(dx) > Math.abs(dy) * 1.5) step(dx < 0 ? 1 : -1)
    },
  }
}

export default function App() {
  const [data, setData] = useState(null)
  const [problem, setProblem] = useState(null)
  const [theme, setTheme] = useState(local.get('theme', 'tahoe'))
  const [page, setPage] = useState(PAGES.find((p) => p.id === location.hash.slice(1))?.id || 'home')
  const failures = useRef(0)
  const [waitingForTap, start] = useAutoFullscreen()
  useWakeLock()

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    local.set('theme', theme)
  }, [theme])

  useEffect(() => {
    history.replaceState(null, '', location.pathname + location.search + '#' + page)
  }, [page])


  const refresh = useCallback(async () => {
    try {
      const next = await api('state')
      next.fetchedAt = Date.now()
      failures.current = 0
      setData(next)
      setProblem(null)
    } catch (e) {
      // ride out short drops: keep the last data until three polls in a row fail
      if (e.status !== 401 && ++failures.current < 3) return
      setProblem(DISCONNECTED[e.status] || DISCONNECTED.other)
    }
  }, [])

  useEffect(() => {
    refresh()
    const t = setInterval(() => !document.hidden && refresh(), 2000)
    return () => clearInterval(t)
  }, [refresh])

  // On the website, the page around the demo can switch its theme and page, and show an alert.
  useEffect(() => {
    if (!DEMO) return
    const fromPage = (e) => {
      if (e.origin !== location.origin) return
      if (e.data?.macdeckTheme) setTheme(e.data.macdeckTheme)
      if (PAGES.some((p) => p.id === e.data?.macdeckPage)) setPage(e.data.macdeckPage)
      if (e.data?.macdeckAlert) api('demo/alert', { method: 'POST', body: e.data.macdeckAlert }).then(refresh)
    }
    window.addEventListener('message', fromPage)
    return () => window.removeEventListener('message', fromPage)
  }, [refresh])

  const step = (by) => {
    const i = PAGES.findIndex((p) => p.id === page)
    setPage(PAGES[(i + by + PAGES.length) % PAGES.length].id)
  }

  useEffect(() => {
    const onKey = (e) => {
      if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return
      if (e.key === 'ArrowRight') step(1)
      if (e.key === 'ArrowLeft') step(-1)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  const swipe = useSwipe(step)
  const views = {
    home: <Home data={data} go={setPage} refresh={refresh} />,
    music: <Music data={data} refresh={refresh} />,
    keys: <Keys data={data} />,
    mac: <Mac data={data} />,
    calendar: <Calendar data={data} />,
    notes: <Notes data={data} refresh={refresh} />,
    settings: <Settings data={data} theme={theme} setTheme={setTheme} />,
  }

  return (
    <div className="app" {...swipe}>
      <nav className="dock" aria-label="Pages">
        {PAGES.map((p) => (
          <button key={p.id} onClick={() => setPage(p.id)} aria-label={p.label} aria-current={p.id === page ? 'page' : undefined}>
            <Icon name={p.id} />
          </button>
        ))}
      </nav>
      <main className={'page page-' + page} key={page}>
        {problem && page !== 'settings' ? (
          <div className="tile message">
            <h2>Not connected</h2>
            <p>{problem}</p>
          </div>
        ) : (
          views[page]
        )}
      </main>
      <Banner data={data} />
      <RestScreen data={data} />
      {waitingForTap && <StartScreen onStart={start} />}
    </div>
  )
}
