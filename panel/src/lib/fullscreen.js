// Phones only allow full screen right after a tap. The panel asks for one tap when it opens,
// and any later tap restores full screen if the phone left it. A Mac browser never does this.
import { useEffect, useState } from 'react'
import { DEMO, local } from './api.js'

const isTouch = () => window.matchMedia?.('(pointer: coarse)').matches
const isInstalled = () =>
  window.matchMedia?.('(display-mode: fullscreen)').matches || window.matchMedia?.('(display-mode: standalone)').matches

export const autoFullscreen = () => local.get('fullscreen', isTouch() ? 'auto' : 'off') === 'auto'

export function setAutoFullscreen(on) {
  local.set('fullscreen', on ? 'auto' : 'off')
  if (on) enterFullscreen()
}

export function enterFullscreen() {
  const root = document.documentElement
  if (document.fullscreenElement || !root.requestFullscreen) return Promise.resolve()
  return root
    .requestFullscreen({ navigationUI: 'hide' })
    .then(() => screen.orientation?.lock?.('landscape').catch(() => {}))
    .catch(() => {})
}

// Returns [needs the start screen, start()].
export function useAutoFullscreen() {
  const wanted = () => !DEMO && autoFullscreen() && !isInstalled() && !!document.documentElement.requestFullscreen
  const [waiting, setWaiting] = useState(wanted)

  useEffect(() => {
    if (!wanted()) return
    const restore = () => {
      if (wanted() && !document.fullscreenElement) enterFullscreen()
    }
    const onChange = () => {
      if (document.fullscreenElement) setWaiting(false)
    }
    window.addEventListener('pointerdown', restore, true)
    document.addEventListener('fullscreenchange', onChange)
    return () => {
      window.removeEventListener('pointerdown', restore, true)
      document.removeEventListener('fullscreenchange', onChange)
    }
  }, [])

  return [waiting, () => {
    enterFullscreen()
    setWaiting(false)
  }]
}
