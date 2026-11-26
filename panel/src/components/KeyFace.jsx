import { useState } from 'react'
import { iconUrl } from '../lib/api.js'
import Icon, { hasIcon } from './Icon.jsx'

const BUILTIN_ICONS = {
  mute: 'mute',
  vol_up: 'volume-up',
  vol_down: 'volume-down',
  dark_mode: 'moon',
  screenshot: 'camera',
  mission_control: 'windows',
  launchpad: 'launchpad',
  sleep_display: 'sleep',
  play_pause: 'play',
}
const KIND_ICONS = { app: 'app', url: 'link', keys: 'command', shell: 'terminal', macro: 'steps' }

export function defaultIcon(k) {
  return k.type === 'builtin' ? BUILTIN_ICONS[k.builtin ?? k.value] || 'bolt' : KIND_ICONS[k.type] || 'star'
}

// What a key shows: an icon the user named, text they typed (an emoji, letters), the real
// app or site icon from the Mac, or a line icon for the action.
export default function KeyFace({ k }) {
  const [broken, setBroken] = useState(false)
  const chosen = (k.icon || '').trim()
  if (chosen && hasIcon(chosen)) return <Icon name={chosen} />
  if (chosen) return <span className="text">{chosen}</span>
  if ((k.type === 'app' || k.type === 'url') && k.id && !broken) {
    return <img src={iconUrl(k.id)} alt="" onError={() => setBroken(true)} />
  }
  return <Icon name={defaultIcon(k)} />
}
