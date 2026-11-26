import { useState } from 'react'
import Icon from '../components/Icon.jsx'
import KeyFace from '../components/KeyFace.jsx'
import { api } from '../lib/api.js'

function columns(count) {
  if (count <= 6) return 3
  if (count <= 8) return 4
  if (count <= 15) return 5
  return 6
}

// Keys with the same folder name sit behind one folder tile. A folder named after the app
// in front on the Mac moves to the start and is outlined.
function topLevel(keys, frontApp) {
  const tiles = []
  const folders = new Map()
  for (const k of keys) {
    if (!k.folder) {
      tiles.push(k)
    } else if (!folders.has(k.folder)) {
      const folder = { folder: k.folder, color: k.color, count: 0, current: k.folder.toLowerCase() === frontApp }
      folders.set(k.folder, folder)
      tiles.push(folder)
    }
    if (k.folder) folders.get(k.folder).count++
  }
  return tiles.sort((a, b) => (b.current ? 1 : 0) - (a.current ? 1 : 0))
}

export default function Keys({ data }) {
  const [openFolder, setOpenFolder] = useState(null)
  const keys = data?.shortcuts || []

  if (!keys.length) {
    return (
      <div className="tile message">
        <h2>No keys yet</h2>
        <p>Add keys in Settings on your Mac.</p>
      </div>
    )
  }

  const press = (k) => {
    navigator.vibrate?.(12)
    api('shortcut/' + k.id, { method: 'POST' }).catch(() => {})
  }

  const tiles = openFolder
    ? [{ back: true }, ...keys.filter((k) => k.folder === openFolder)]
    : topLevel(keys, (data?.front || '').toLowerCase())

  return (
    <div className="keys" style={{ '--cols': columns(tiles.length) }}>
      {tiles.map((t) => {
        if (t.back) {
          return (
            <button key="back" className="key back" onClick={() => setOpenFolder(null)}>
              <span className="face"><Icon name="back" /></span>
              <span className="name">{openFolder}</span>
            </button>
          )
        }
        if (!t.id) {
          return (
            <button key={'folder:' + t.folder} className={'key' + (t.current ? ' current' : '')} style={{ '--key': t.color }} onClick={() => setOpenFolder(t.folder)}>
              <span className="face"><Icon name="folder" /></span>
              <span className="name">{t.folder}</span>
              <small>{t.current ? 'In use now' : `${t.count} keys`}</small>
            </button>
          )
        }
        return (
          <button key={t.id} className="key" style={{ '--key': t.color }} onClick={() => press(t)} aria-pressed={t.on == null ? undefined : t.on}>
            <span className="face"><KeyFace k={t} /></span>
            <span className="name">{t.label}</span>
          </button>
        )
      })}
    </div>
  )
}
